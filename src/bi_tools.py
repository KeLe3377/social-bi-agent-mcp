"""Business Intelligence (BI) Analytics Tools for Social BI Agent.
Implements:
1. Computation Pushdown: Exact SOV (Share of Voice), MoM growth rates, Net Sentiment Score (NPS).
2. Aspect Sentiment Clustering: Groups unstructured customer praise and complaints into actionable categories.
3. Proof-backed post retrieval: Returns verifiable quotes with sanitization.
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from .entity_extractor import extract_entities_from_text, load_catalog
from .sanitizer import sanitize_post_dict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
METRICS_PATH = DATA_DIR / "sample_brand_metrics.json"
POSTS_PATH = DATA_DIR / "sample_social_posts.json"

def load_brand_metrics(path: Optional[Path] = None) -> Dict[str, Any]:
    p = path or METRICS_PATH
    if not p.exists():
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def load_social_posts(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    p = path or POSTS_PATH
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def tool_extract_entities(text: str) -> Dict[str, Any]:
    """MCP Tool: Extract brand/product entities, normalize aliases to standard SKU, and detect sentiment aspects."""
    return extract_entities_from_text(text)

def tool_query_brand_metrics(brand_name: Optional[str] = None) -> Dict[str, Any]:
    """MCP Tool: Compute deterministic statistics strictly from the actual ingested social posts pool.
    
    No hardcoded market baseline ('大盘') is used; all counts, sentiment ratios, and engagement totals
    are computed dynamically from real/ingested posts in the pool.
    """
    posts = load_social_posts()
    catalog = load_catalog()
    
    matched_posts = []
    for raw_post in posts:
        post = sanitize_post_dict(raw_post)
        text = post.get("raw_text", "")
        if brand_name and brand_name not in text:
            # Also check catalog matched brands
            analysis = extract_entities_from_text(text, catalog)
            if brand_name not in analysis["matched_brands"]:
                continue
        else:
            analysis = extract_entities_from_text(text, catalog)
        matched_posts.append((post, analysis))

    total = len(matched_posts)
    pos_count = sum(1 for _, a in matched_posts if a["sentiment_polarity"] == "POSITIVE")
    neg_count = sum(1 for _, a in matched_posts if a["sentiment_polarity"] == "NEGATIVE")
    neu_count = total - pos_count - neg_count

    total_likes = sum(int(p.get("likes", 0) or 0) for p, _ in matched_posts)
    total_collects = sum(int(p.get("collects", 0) or 0) for p, _ in matched_posts)
    total_comments = sum(int(p.get("comments", 0) or 0) for p, _ in matched_posts)

    platform_dist: Dict[str, int] = {}
    for p, _ in matched_posts:
        plat = p.get("platform", "未知")
        platform_dist[plat] = platform_dist.get(plat, 0) + 1

    return {
        "target_filter": brand_name or "当前分析池全部样本",
        "total_posts_in_pool": len(posts),
        "matched_posts_count": total,
        "platform_distribution": platform_dist,
        "sentiment_counts": {
            "positive": pos_count,
            "negative": neg_count,
            "neutral": neu_count,
        },
        "positive_ratio_pct": round((pos_count / total) * 100, 2) if total else 0.0,
        "negative_ratio_pct": round((neg_count / total) * 100, 2) if total else 0.0,
        "net_sentiment_score": round(((pos_count - neg_count) / total) * 100, 2) if total else 0.0,
        "engagement_totals": {
            "likes": total_likes,
            "collects": total_collects,
            "comments": total_comments,
            "total_interactions": total_likes + total_collects + total_comments,
        },
    }

def tool_cluster_sentiment_aspects(brand_name: Optional[str] = None, polarity: Optional[str] = None) -> Dict[str, Any]:
    """MCP Tool: Cluster unstructured posts into business aspects (功效/质地/包装/服务/价格) with sample proofs."""
    posts = load_social_posts()
    catalog = load_catalog()
    
    aspect_clusters: Dict[str, List[Dict[str, Any]]] = {}
    total_analyzed = 0
    
    for raw_post in posts:
        post = sanitize_post_dict(raw_post)
        analysis = extract_entities_from_text(post.get("raw_text", ""), catalog)
        
        # Filter by brand if requested (check both raw_text substring and catalog matched_brands)
        if brand_name:
            if brand_name not in post.get("raw_text", "") and brand_name not in analysis["matched_brands"]:
                continue
                
        # Filter by polarity if requested (e.g. NEGATIVE)
        if polarity and analysis["sentiment_polarity"] != polarity.upper():
            continue
            
        total_analyzed += 1
        for aspect in analysis["detected_aspects"]:
            if aspect not in aspect_clusters:
                aspect_clusters[aspect] = []
            aspect_clusters[aspect].append({
                "post_id": post.get("post_id"),
                "platform": post.get("platform"),
                "polarity": analysis["sentiment_polarity"],
                "quote_snippet": post.get("raw_text")[:80] + ("..." if len(post.get("raw_text", "")) > 80 else ""),
                "likes": post.get("likes")
            })
            
    # Calculate aspect distribution percentage
    summary = []
    for aspect, items in aspect_clusters.items():
        summary.append({
            "aspect": aspect,
            "post_count": len(items),
            "share_pct": round((len(items) / total_analyzed) * 100, 1) if total_analyzed else 0.0,
            "sample_proofs": items[:2]  # Top 2 quotes as evidence
        })
        
    summary.sort(key=lambda x: x["post_count"], reverse=True)
    
    return {
        "target_brand": brand_name or "全品牌",
        "target_polarity": polarity or "全部",
        "total_posts_analyzed": total_analyzed,
        "aspect_breakdown": summary
    }

def tool_search_social_posts(
    brand: Optional[str] = None,
    keyword: Optional[str] = None,
    aspect: Optional[str] = None,
    limit: int = 5
) -> Dict[str, Any]:
    """MCP Tool: Search social posts by keyword, brand, or aspect with field projection to avoid context explosion."""
    posts = load_social_posts()
    catalog = load_catalog()
    
    matched = []
    for raw_post in posts:
        post = sanitize_post_dict(raw_post)
        analysis = extract_entities_from_text(post.get("raw_text", ""), catalog)
        
        if brand and brand not in post.get("raw_text", "") and brand not in analysis["matched_brands"]:
            continue
        if keyword and keyword not in post.get("raw_text", ""):
            continue
        if aspect and aspect not in analysis["detected_aspects"]:
            continue
            
        matched.append({
            "post_id": post.get("post_id"),
            "platform": post.get("platform"),
            "publish_time": post.get("publish_time"),
            "text": post.get("raw_text"),
            "sentiment": analysis["sentiment_label"],
            "detected_aspects": analysis["detected_aspects"],
            "matched_skus": [s["standard_name"] for s in analysis["matched_skus"]],
            "engagements": post.get("likes", 0) + post.get("collects", 0) + post.get("comments", 0)
        })
        
    return {
        "query_brand": brand,
        "query_keyword": keyword,
        "total_matches": len(matched),
        "results": matched[:limit]
    }

def tool_ingest_social_posts(keyword: str, platform: str = "xhs", limit: int = 5) -> Dict[str, Any]:
    """MCP Tool: Trigger data ingestion pipeline to scrape, clean spam, and ingest fresh social posts."""
    from .ingestion.collector import collect_and_ingest_posts
    return collect_and_ingest_posts(keyword=keyword, platform=platform, limit=limit)

def tool_check_platform_status() -> Dict[str, Any]:
    """MCP Tool: Check which social platforms have valid saved login cookies and current pool size."""
    from .ingestion.mediacrawler_adapter import COOKIE_DIR, COOKIE_FILE_MAP, PLATFORM_DISPLAY, load_cookie_string
    posts = load_social_posts()
    auth_status = {}
    for code, fname in COOKIE_FILE_MAP.items():
        cookie_str = load_cookie_string(code)
        auth_status[code] = {
            "platform_name": PLATFORM_DISPLAY.get(code, code),
            "logged_in": bool(cookie_str),
            "cookie_file_exists": (COOKIE_DIR / fname).exists(),
        }
    return {
        "pool_size": len(posts),
        "platforms": auth_status,
    }

