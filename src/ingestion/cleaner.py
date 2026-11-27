"""ETL and text cleaning pipeline for raw social media content.
Filters spam/water army ads, strips HTML tags, and integrates with PII sanitizer.
"""
import re
from typing import Optional, Tuple
from ..sanitizer import sanitize_review_text
from .base import RawPost, CleanedPost

# HTML tags cleaner
HTML_TAG_REGEX = re.compile(r"<[^>]+>")
HTML_ENTITY_REGEX = re.compile(r"&(?:nbsp|amp|lt|gt|quot|apos);", re.IGNORECASE)

# Spam / Water Army advertisement patterns
SPAM_PATTERNS = [
    (re.compile(r"(加[vV微微]|微信[:：\s]*)[a-zA-Z0-9_\-]{5,20}"), "引流私信/加微"),
    (re.compile(r"(兼职|刷单|日赚|点赞赚钱|躺赚|无门槛)"), "黑产兼职广告"),
    (re.compile(r"(高仿|原单|复刻|一比一|顶级货)"), "假冒侵权引流"),
    (re.compile(r"(点击链接领券|领内部优惠券|私聊送好礼|返利群)"), "淘客导流推广")
]

def clean_raw_post_text(text: str) -> str:
    """Strip HTML tags, decode entities, and normalize whitespace."""
    if not text:
        return ""
    # Strip HTML
    clean = HTML_TAG_REGEX.sub(" ", text)
    clean = HTML_ENTITY_REGEX.sub(" ", clean)
    # Normalize whitespaces
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean

def filter_spam_advertisement(text: str) -> Tuple[bool, Optional[str]]:
    """Detect if a post is spam/water army advertisement. Returns (is_spam, reason)."""
    for regex, reason in SPAM_PATTERNS:
        if regex.search(text):
            return True, reason
    return False, None

def transform_raw_to_cleaned(raw: RawPost) -> CleanedPost:
    """Transform raw post through HTML strip, spam detection, and privacy sanitization."""
    stripped_text = clean_raw_post_text(raw.raw_content)
    is_spam, reason = filter_spam_advertisement(stripped_text)
    
    # If not spam, apply privacy masking (phone numbers, emails, prompt injections)
    sanitized_text = sanitize_review_text(stripped_text)
    
    return CleanedPost(
        post_id=raw.post_id,
        platform=raw.platform,
        publish_time=raw.publish_time,
        author_type=raw.author_type,
        raw_text=sanitized_text,
        likes=raw.likes,
        collects=raw.collects,
        comments=raw.comments,
        is_spam=is_spam,
        spam_reason=reason
    )
