"""Entity Extractor and Normalization module for Social BI Agent.
Performs:
1. Named Entity Recognition (NER) for brands & products from unstructured social text.
2. Alias normalization & entity disambiguation (e.g. '小绿瓶' -> '珀澜清爽修护精华液').
3. Aspect-based sentiment analysis (功效, 质地, 包装, 客服/服务, 性价比/价格).
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from .sanitizer import sanitize_review_text

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_sku_catalog.json"

# Aspect dictionary with trigger keywords
ASPECT_KEYWORDS = {
    "功效维稳": ["修护", "退红", "维稳", "抗老", "紧致", "脸色没垮", "好用", "保湿度"],
    "质地肤感": ["清爽", "水状", "不粘腻", "搓泥", "厚重", "油腻", "闷痘", "紧绷"],
    "包装设计": ["滴管", "漏液", "包装", "反人类", "白管", "泵头"],
    "客户服务": ["客服", "换货", "态度差", "不处理", "物流", "慢"],
    "价格大促": ["性价比", "降价", "双十一", "买一送一", "便宜", "学生党", "大促", "划算"]
}

POSITIVE_WORDS = ["好用", "救命", "绝了", "回购", "性价比拉满", "划算", "不粘腻", "不紧绷", "推荐", "顶", "在线"]
NEGATIVE_WORDS = ["避雷", "搓泥", "刺鼻", "油皮慎入", "反人类", "太差了", "漏液", "再也不买", "闷痘", "差"]

def load_catalog(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    p = path or CATALOG_PATH
    if not p.exists():
        return []
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def extract_entities_from_text(text: str, catalog: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Extract entities, disambiguate aliases, and tag sentiment aspects from unstructured text."""
    clean_text = sanitize_review_text(text)
    items = catalog if catalog is not None else load_catalog()
    
    matched_brands = set()
    matched_skus = []
    
    # 1. Entity Recognition & Disambiguation via Catalog Aliases
    for sku in items:
        brand = sku.get("brand", "")
        if brand and brand in clean_text:
            matched_brands.add(brand)
            
        # Check standard name and aliases
        candidates = [sku.get("standard_name", "")] + sku.get("aliases", [])
        for alias in candidates:
            if alias and alias in clean_text:
                matched_skus.append({
                    "matched_alias": alias,
                    "standard_id": sku.get("standard_id"),
                    "standard_name": sku.get("standard_name"),
                    "brand": brand,
                    "category": sku.get("category"),
                    "msrp_cny": sku.get("msrp_cny")
                })
                if brand:
                    matched_brands.add(brand)
                break
                
    # 2. Aspect Detection
    detected_aspects = []
    for aspect, kws in ASPECT_KEYWORDS.items():
        for kw in kws:
            if kw in clean_text:
                detected_aspects.append(aspect)
                break
                
    # 3. Sentiment Polarity
    pos_score = sum(1 for w in POSITIVE_WORDS if w in clean_text)
    neg_score = sum(1 for w in NEGATIVE_WORDS if w in clean_text)
    
    if neg_score > pos_score:
        polarity = "NEGATIVE"
        sentiment_label = "负向 (差评/槽点)"
    elif pos_score > neg_score:
        polarity = "POSITIVE"
        sentiment_label = "正向 (好评/安利)"
    else:
        polarity = "NEUTRAL"
        sentiment_label = "中性 / 客观对比"
        
    return {
        "sanitized_input": clean_text,
        "matched_brands": sorted(list(matched_brands)),
        "matched_skus": matched_skus,
        "detected_aspects": detected_aspects,
        "sentiment_polarity": polarity,
        "sentiment_label": sentiment_label,
        "aspect_count": len(detected_aspects),
        "has_standard_sku": len(matched_skus) > 0
    }
