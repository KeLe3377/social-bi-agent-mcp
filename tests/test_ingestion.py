"""Pytest suite for Data Ingestion, Spam Filtering, and Scraper Pipeline."""
import json
from pathlib import Path
from src.ingestion.cleaner import clean_raw_post_text, filter_spam_advertisement, transform_raw_to_cleaned
from src.ingestion.base import RawPost
from src.ingestion.collector import collect_and_ingest_posts
from src.ingestion.mediacrawler_adapter import MediaCrawlerAdapter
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

def test_mediacrawler_jsonl_record_normalization():
    adapter = MediaCrawlerAdapter(platform="xhs")
    rec = {
        "note_id": "66aa1122",
        "title": "小绿瓶实测",
        "desc": "换季泛红全靠它，不粘腻！",
        "nickname": "护肤达人",
        "liked_count": 820,
        "collected_count": 300,
        "comment_count": 45
    }
    post = adapter._record_to_raw_post(rec)
    assert post is not None
    assert post.post_id == "MC-XHS-66aa1122"
    assert post.platform == "小红书"
    assert "【小绿瓶实测】换季泛红全靠它" in post.raw_content
    assert post.author_type == "KOC"

def test_collector_pipeline_no_fake_data_and_mcp_tool(tmp_path, monkeypatch):
    # Verify that when MediaCrawler returns no real JSONL, ZERO fabricated data is injected
    import subprocess
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr=""))

    temp_target = tmp_path / "temp_posts.json"
    result = collect_and_ingest_posts(
        keyword="森马",
        platform="xhs",
        limit=5,
        target_file=temp_target
    )
    assert result["scraped_count"] == 0
    assert result["ingested_count"] == 0
    assert result["scrape_mode"] == "empty"
    assert temp_target.exists()
    assert json.loads(temp_target.read_text(encoding="utf-8")) == []

    # Test FastMCP tool invocation also returns honest empty result without fake data
    import src.bi_tools as bi_tools
    monkeypatch.setattr("src.ingestion.collector.DEFAULT_DATA_FILE", temp_target)
    mcp_res = ingest_social_posts("森马", platform="xhs", limit=2)
    data = json.loads(mcp_res)
    assert data["scraped_count"] == 0
    assert data["platform"] == "小红书"
