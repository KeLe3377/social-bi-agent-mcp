"""Local FastAPI Server for Social BI Agent.
Serves the interactive frontend and executes real Python MCP tools (including Playwright headless browser).
"""
from pathlib import Path
from typing import Any, Dict
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .bi_tools import (
    load_social_posts,
    tool_check_platform_status,
    tool_cluster_sentiment_aspects,
    tool_extract_entities,
    tool_ingest_social_posts,
    tool_query_brand_metrics,
    tool_search_social_posts,
)
from .ingestion.playwright_crawler import COOKIE_DIR, login_and_save_state, normalize_platform

DOCS_HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"

app = FastAPI(title="Social BI Agent Local Server")

class ToolRequest(BaseModel):
    arguments: Dict[str, Any] = {}

@app.get("/", response_class=HTMLResponse)
def serve_index():
    if not DOCS_HTML.exists():
        raise HTTPException(status_code=404, detail="docs/index.html not found")
    return DOCS_HTML.read_text(encoding="utf-8")

@app.get("/api/status")
def get_status():
    posts = load_social_posts()
    cookies = {}
    for plat in ("xhs", "douyin", "weibo"):
        cookies[plat] = (COOKIE_DIR / f"{plat}_state.json").exists()
    return {
        "backend": "local_python_playwright",
        "pool_size": len(posts),
        "cookies": cookies
    }

@app.post("/api/tool/{tool_name}")
def execute_tool(tool_name: str, req: ToolRequest):
    args = req.arguments or {}
    if tool_name == "query_brand_metrics":
        return tool_query_brand_metrics(brand_name=args.get("brand_name"))
    elif tool_name == "cluster_sentiment_aspects":
        return tool_cluster_sentiment_aspects(
            brand_name=args.get("brand_name"),
            polarity=args.get("polarity")
        )
    elif tool_name == "extract_unstructured_entities":
        return tool_extract_entities(text=args.get("text", ""))
    elif tool_name == "search_social_posts":
        return tool_search_social_posts(
            brand=args.get("brand"),
            keyword=args.get("keyword"),
            aspect=args.get("aspect"),
            limit=int(args.get("limit", 5))
        )
    elif tool_name == "ingest_social_posts":
        # Runs real MediaCrawler + cleaner + sanitizer
        return tool_ingest_social_posts(
            keyword=args.get("keyword", "珀澜"),
            platform=args.get("platform", "xhs"),
            limit=int(args.get("limit", 5))
        )
    elif tool_name == "check_platform_status":
        return tool_check_platform_status()
    else:
        raise HTTPException(status_code=404, detail=f"Unknown tool: {tool_name}")

@app.post("/api/login/{platform}")
def trigger_login(platform: str):
    plat = normalize_platform(platform)
    saved_path = login_and_save_state(plat, timeout_sec=90)
    if not saved_path:
        return {
            "status": "not_logged_in",
            "platform": plat,
            "message": "未检测到真实登录态 Cookie（请确认已在弹出的浏览器窗口中完成扫码，且服务需在本地桌面终端启动）"
        }
    return {"status": "ok", "platform": plat, "cookie_file": str(saved_path)}

@app.post("/api/clear_pool")
def clear_pool():
    """Clear all posts in the local analysis pool so only freshly scraped real data is analyzed."""
    from .bi_tools import POSTS_PATH
    POSTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    POSTS_PATH.write_text("[]", encoding="utf-8")
    return {"status": "ok", "pool_size": 0}

def main():
    print("🚀 Social BI Agent 本地真机后端启动中...")
    print("🌐 请在浏览器打开: http://127.0.0.1:8765")
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")

if __name__ == "__main__":
    main()
