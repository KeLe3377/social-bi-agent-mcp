"""End-to-End Collector and Ingestion pipeline runner.
Powered by Playwright headless browser multi-platform crawler (xhs/douyin/weibo).
"""
import argparse
import json
from pathlib import Path
from typing import Any, Dict, Optional
from .cleaner import transform_raw_to_cleaned
from .mediacrawler_adapter import MediaCrawlerAdapter
from .playwright_crawler import login_and_save_state

DEFAULT_DATA_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "sample_social_posts.json"

def collect_and_ingest_posts(
    keyword: str,
    platform: str = "xhs",
    limit: int = 10,
    target_file: Optional[Path] = None,
    append_mode: bool = True,
    headless: bool = False,
) -> Dict[str, Any]:
    """Execute end-to-end ingestion pipeline: MediaCrawler -> Clean HTML -> Filter Spam -> Sanitize PII -> Ingest."""
    p_file = target_file or DEFAULT_DATA_FILE
    crawler = MediaCrawlerAdapter(platform=platform, headless=headless)

    # 1. Fetch raw posts via Playwright (with graceful fallback)
    raw_posts = crawler.search(keyword=keyword, limit=limit)

    # 2. Clean and filter spam
    cleaned_valid = []
    spam_filtered = []

    for raw in raw_posts:
        cleaned = transform_raw_to_cleaned(raw)
        if cleaned.is_spam:
            spam_filtered.append({
                "post_id": cleaned.post_id,
                "reason": cleaned.spam_reason,
                "snippet": cleaned.raw_text[:50]
            })
        else:
            cleaned_valid.append({
                "post_id": cleaned.post_id,
                "platform": cleaned.platform,
                "publish_time": cleaned.publish_time,
                "author_type": cleaned.author_type,
                "raw_text": cleaned.raw_text,
                "likes": cleaned.likes,
                "collects": cleaned.collects,
                "comments": cleaned.comments
            })

    # 3. Save to target data pool
    if p_file.exists() and append_mode:
        with open(p_file, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except Exception:
                existing = []
        existing_ids = {x.get("post_id") for x in existing}
        new_added = [p for p in cleaned_valid if p["post_id"] not in existing_ids]
        combined = existing + new_added
    else:
        combined = cleaned_valid
        new_added = cleaned_valid

    p_file.parent.mkdir(parents=True, exist_ok=True)
    with open(p_file, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)

    return {
        "target_keyword": keyword,
        "platform": crawler.platform_name,
        "scrape_mode": crawler.last_mode,
        "scrape_notice": crawler.last_notice,
        "scraped_count": len(raw_posts),
        "spam_filtered_count": len(spam_filtered),
        "spam_samples": spam_filtered[:3],
        "ingested_count": len(new_added),
        "total_pool_size": len(combined),
        "target_file": str(p_file)
    }

def main():
    parser = argparse.ArgumentParser(description="Social BI Agent Playwright Ingestion Pipeline")
    parser.add_argument("--keyword", type=str, default="珀澜", help="Target keyword or brand to search")
    parser.add_argument("--platform", type=str, default="xhs", help="Platform: xhs(小红书) / douyin(抖音) / weibo(微博)")
    parser.add_argument("--limit", type=int, default=5, help="Number of posts to fetch")
    parser.add_argument("--login", type=str, default="", help="Launch headful Chromium to scan QR login for platform (xhs/douyin/weibo)")
    args = parser.parse_args()

    if args.login:
        saved = login_and_save_state(args.login)
        print(f"✅ 登录态已保存至: {saved}")
        return

    print("🚀 [INIT] 启动 Playwright 多平台社交媒体采集与清洗流水线...")
    print(f"📡 [SCRAPE] 目标关键词: '{args.keyword}' | 平台: {args.platform} | 抓取条数: {args.limit}")

    result = collect_and_ingest_posts(keyword=args.keyword, platform=args.platform, limit=args.limit)

    print(f"🌐 [MODE] {result['scrape_mode']} — {result['scrape_notice']}")
    print(f"✅ [CLEAN] 成功获取: {result['scraped_count']} 条")
    print(f"🛡️ [FILTER] 识别并过滤垃圾/水军广告: {result['spam_filtered_count']} 条")
    print(f"📦 [INGEST] 成功脱敏并入库有效数据: {result['ingested_count']} 条 (当前分析池总量: {result['total_pool_size']} 条)")

if __name__ == "__main__":
    main()
