"""Pytest suite for Data Ingestion, Spam Filtering, and Scraper Pipeline."""
import json
from pathlib import Path
from src.ingestion.cleaner import clean_raw_post_text, filter_spam_advertisement, transform_raw_to_cleaned
from src.ingestion.base import RawPost
from src.ingestion.collector import collect_and_ingest_posts
from src.server import ingest_social_posts

def test_cleaner_html_and_spam_detection():
    # 1. HTML strip
    raw_html = "<p>这款<span>小绿瓶</span>非常好用！<a href='#'>#种草</a>&nbsp;&nbsp;</p>"
    clean = clean_raw_post_text(raw_html)
    assert "<p>" not in clean
    assert "<span>" not in clean
    assert "&nbsp;" not in clean
    assert "小绿瓶" in clean

    # 2. Spam advertisement detection
    spam_text = "买大红瓶找我，加微：wx_vip8888 兼职刷单躺赚领内部优惠券！"
    is_spam, reason = filter_spam_advertisement(spam_text)
    assert is_spam is True
    assert reason is not None

    # 3. Clean review without spam
    good_text = "换季泛红用了珀澜小绿瓶真的绝了，推荐！"
    is_spam_good, _ = filter_spam_advertisement(good_text)
    assert is_spam_good is False

def test_transform_raw_to_cleaned():
    raw = RawPost(
        post_id="TEST-001",
        platform="小红书",
        publish_time="2026-10-20 12:00:00",
        raw_content="<p>好用！联系电话 13912345678</p>",
        likes=100
    )
    cleaned = transform_raw_to_cleaned(raw)
    assert "<p>" not in cleaned.raw_text
    assert "13912345678" not in cleaned.raw_text
    assert "[PHONE_REDACTED]" in cleaned.raw_text
    assert cleaned.is_spam is False

def test_collector_pipeline_and_mcp_tool(tmp_path):
    temp_target = tmp_path / "temp_posts.json"
    result = collect_and_ingest_posts(
        keyword="欧韵",
        platform="小红书测试",
        limit=5,
        target_file=temp_target
    )
    assert result["scraped_count"] == 5
    assert result["ingested_count"] > 0
    assert result["scrape_mode"] in ("playwright_live", "fallback_simulation")
    assert temp_target.exists()

    # Test FastMCP tool invocation
    mcp_res = ingest_social_posts("珀澜", platform="xhs", limit=2)
    data = json.loads(mcp_res)
    assert "scraped_count" in data
    assert data["scraped_count"] == 2
    assert data["platform"] == "小红书"
