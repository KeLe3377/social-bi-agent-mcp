"""Secondary Development Adapter for NanmiCoder/MediaCrawler.
Directly orchestrates the full MediaCrawler engine (CDP/Playwright anti-detect, Cookie/QR auth,
multi-platform signing, and comment extraction) and feeds outputs into our ETL & BI pipeline.
Zero synthetic/fabricated data is ever injected into the real pipeline.
"""
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from .base import BaseScraper, RawPost

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MEDIACRAWLER_DIR = BASE_DIR.parent / "repos" / "MediaCrawler"
RAW_OUTPUT_DIR = BASE_DIR / "data" / "mediacrawler_raw"
COOKIE_DIR = BASE_DIR / "data" / "cookies"

PLATFORM_MAP = {
    "小红书": "xhs",
    "xhs": "xhs",
    "抖音": "dy",
    "douyin": "dy",
    "dy": "dy",
    "微博": "wb",
    "weibo": "wb",
    "wb": "wb",
    "b站": "bili",
    "bilibili": "bili",
    "bili": "bili",
    "快手": "ks",
    "ks": "ks",
    "知乎": "zhihu",
    "zhihu": "zhihu",
}

PLATFORM_DISPLAY = {
    "xhs": "小红书",
    "dy": "抖音",
    "wb": "微博",
    "bili": "B站",
    "ks": "快手",
    "zhihu": "知乎",
}

COOKIE_FILE_MAP = {
    "xhs": "xhs_state.json",
    "dy": "douyin_state.json",
    "wb": "weibo_state.json",
}

COOKIE_DOMAIN_FILTER = {
    "xhs": "xiaohongshu",
    "dy": "douyin",
    "wb": "weibo",
}

def map_platform_code(platform: str) -> str:
    key = (platform or "xhs").strip().lower()
    return PLATFORM_MAP.get(key, "xhs")


def load_cookie_string(platform_code: str) -> Optional[str]:
    """Extract cookie header string from saved Playwright storage_state JSON."""
    fname = COOKIE_FILE_MAP.get(platform_code)
    if not fname:
        return None
    cookie_path = COOKIE_DIR / fname
    if not cookie_path.exists():
        return None
    try:
        data = json.loads(cookie_path.read_text(encoding="utf-8"))
        domain_kw = COOKIE_DOMAIN_FILTER.get(platform_code, "")
        pairs = [
            f"{c['name']}={c['value']}"
            for c in data.get("cookies", [])
            if not domain_kw or domain_kw in c.get("domain", "")
        ]
        return "; ".join(pairs) if pairs else None
    except Exception:
        return None


class MediaCrawlerAdapter(BaseScraper):
    """Orchestrates MediaCrawler CLI and converts JSONL outputs into standardized RawPost items."""

    def __init__(self, platform: str = "xhs", headless: bool = True, timeout_sec: int = 120):
        self.platform_code = map_platform_code(platform)
        self.platform_name = PLATFORM_DISPLAY.get(self.platform_code, self.platform_code)
        self.headless = headless
        self.timeout_sec = timeout_sec
        self.last_mode = "uninitialized"
        self.last_notice = ""

    def search(self, keyword: str, limit: int = 10) -> List[RawPost]:
        if not (MEDIACRAWLER_DIR / "main.py").exists():
            self.last_mode = "error"
            self.last_notice = f"未找到 MediaCrawler 引擎目录: {MEDIACRAWLER_DIR}"
            return []

        RAW_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        cookie_str = load_cookie_string(self.platform_code)

        cmd = [
            sys.executable,
            str(MEDIACRAWLER_DIR / "main.py"),
            "--platform", self.platform_code,
            "--type", "search",
            "--keywords", keyword,
            "--crawler_max_notes_count", str(limit),
            "--save_data_option", "jsonl",
            "--save_data_path", str(RAW_OUTPUT_DIR),
            "--headless", "true" if self.headless else "false",
        ]

        if cookie_str:
            cmd.extend(["--lt", "cookie", "--cookies", cookie_str])
        else:
            cmd.extend(["--lt", "qrcode"])

        before_ts = time.time()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(MEDIACRAWLER_DIR),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_sec,
            )
            parsed = self._collect_jsonl_outputs(since_ts=before_ts - 5, limit=limit)
            if parsed:
                self.last_mode = "mediacrawler_live"
                self.last_notice = f"MediaCrawler 真实采集成功（平台: {self.platform_name}, 捕获 {len(parsed)} 条真实数据）"
                return parsed
            else:
                self.last_mode = "empty"
                tail = (proc.stderr or proc.stdout or "")[-400:].strip()
                self.last_notice = (
                    f"MediaCrawler 未返回有效数据 (exit={proc.returncode}, 认证={'Cookie' if cookie_str else 'QRCode'})。"
                    f"日志摘要: {tail}"
                )
                return []
        except subprocess.TimeoutExpired:
            parsed = self._collect_jsonl_outputs(since_ts=before_ts - 5, limit=limit)
            if parsed:
                self.last_mode = "mediacrawler_partial"
                self.last_notice = f"MediaCrawler 达到超时上限但已回收 {len(parsed)} 条真实数据"
                return parsed
            self.last_mode = "timeout"
            self.last_notice = f"MediaCrawler 执行超时 ({self.timeout_sec}s)，未生成数据"
            return []
        except Exception as exc:
            self.last_mode = "error"
            self.last_notice = f"MediaCrawler 调用异常: {exc}"
            return []

    def _collect_jsonl_outputs(self, since_ts: float, limit: int) -> List[RawPost]:
        """Parse MediaCrawler JSONL output files (contents + comments) into RawPost list."""
        results: List[RawPost] = []
        platform_dir = RAW_OUTPUT_DIR / self.platform_code / "jsonl"
        if not platform_dir.exists():
            return results

        jsonl_files = sorted(
            [f for f in platform_dir.glob("*.jsonl") if f.stat().st_mtime >= since_ts],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for jf in jsonl_files:
            with open(jf, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue

                    post = self._record_to_raw_post(rec)
                    if post:
                        results.append(post)
                        if len(results) >= limit:
                            return results
        return results

    def _record_to_raw_post(self, rec: Dict[str, Any]) -> Optional[RawPost]:
        """Normalize heterogeneous MediaCrawler platform fields (xhs/dy/wb) to RawPost."""
        content = (
            rec.get("content")
            or rec.get("desc")
            or rec.get("title")
            or rec.get("note_desc")
            or ""
        ).strip()
        if not content:
            return None

        title = rec.get("title", "").strip()
        if title and title != content and title not in content:
            content = f"【{title}】{content}"

        post_id = str(
            rec.get("comment_id")
            or rec.get("note_id")
            or rec.get("aweme_id")
            or rec.get("id")
            or int(time.time() * 1000)
        )
        author = str(rec.get("nickname") or rec.get("user_name") or "社媒用户")
        likes = int(rec.get("liked_count") or rec.get("like_count") or rec.get("attitudes_count") or 0)
        collects = int(rec.get("collected_count") or rec.get("collect_count") or 0)
        comments = int(rec.get("comment_count") or rec.get("comments_count") or 0)
        pub_time = str(rec.get("create_time") or rec.get("time") or time.strftime("%Y-%m-%d %H:%M:%S"))

        return RawPost(
            post_id=f"MC-{self.platform_code.upper()}-{post_id}",
            platform=self.platform_name,
            publish_time=pub_time,
            author_name=author,
            author_type="KOC" if likes > 500 else "普通用户",
            raw_content=content,
            likes=likes,
            collects=collects,
            comments=comments,
            raw_metadata={"source_engine": "MediaCrawler"},
        )
