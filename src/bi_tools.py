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
    """MCP Tool: Query deterministic brand metrics including SOV (Share of Voice), MoM growth, and Net Sentiment Score.
    
    Computation is pushed down to backend to completely prevent model arithmetic hallucinations.
    """
    raw_data = load_brand_metrics()
    total_market = raw_data.get("total_category_mentions", 1)
    brands = raw_data.get("brands", [])
    
    results = []
    for b in brands:
        mentions = b.get("mentions", 0)
        prev_mentions = b.get("prev_mentions", 0)
        gmv = b.get("gmv_wan_cny", 0.0)
        prev_gmv = b.get("prev_gmv_wan_cny", 0.0)
        pos = b.get("positive_mentions", 0)
        neg = b.get("negative_mentions", 0)
        
        # Exact calculations
        sov_pct = round((mentions / total_market) * 100, 2)
        mentions_mom_pct = round(((mentions - prev_mentions) / prev_mentions) * 100, 2) if prev_mentions else 0.0
        gmv_mom_pct = round(((gmv - prev_gmv) / prev_gmv) * 100, 2) if prev_gmv else 0.0
        net_sentiment_score = round(((pos - neg) / mentions) * 100, 2) if mentions else 0.0
        
        item = {
            "brand_name": b.get("brand_name"),
            "period": raw_data.get("period"),
            "total_mentions": mentions,
            "sov_pct": sov_pct,
            "mentions_mom_pct": mentions_mom_pct,
            "gmv_wan_cny": gmv,
            "gmv_mom_pct": gmv_mom_pct,
            "net_sentiment_score": net_sentiment_score,
            "positive_ratio_pct": round((pos / mentions) * 100, 2) if mentions else 0.0,
            "negative_ratio_pct": round((neg / mentions) * 100, 2) if mentions else 0.0,
            "avg_discount_rate": b.get("avg_discount_rate")
        }
        
        if not brand_name or brand_name in b.get("brand_name", ""):
            results.append(item)
            
    # Sort by SOV descending
    results.sort(key=lambda x: x["sov_pct"], reverse=True)
    for rank, item in enumerate(results, start=1):
        item["sov_rank"] = rank
        
    return {
        "category_name": raw_data.get("category_name"),
        "total_category_mentions": total_market,
        "matched_brand_count": len(results),
        "brands": results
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
        
        # Filter by brand if requested
        if brand_name:
            if brand_name not in analysis["matched_brands"]:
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
        
        if brand and brand not in analysis["matched_brands"]:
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

def tool_ingest_social_posts(keyword: str, platform: str = "微博公开流", limit: int = 5) -> Dict[str, Any]:
    """MCP Tool: Trigger data ingestion pipeline to scrape, clean spam, and ingest fresh social posts."""
    from .ingestion.collector import collect_and_ingest_posts
    return collect_and_ingest_posts(keyword=keyword, platform=platform, limit=limit)

