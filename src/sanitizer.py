"""Data sanitization and privacy guardrails for Social BI Agent.
Prevents prompt injections in user reviews, masks personal contact info, and truncates text to avoid context explosion.
"""
import re
from typing import Any, Dict

# Regex for sensitive customer data
PHONE_REGEX = re.compile(r"1[3-9]\d{9}")
EMAIL_REGEX = re.compile(r"[\w\.-]+@[\w\.-]+\.\w+")
ORDER_REGEX = re.compile(r"(订单号?[:：\s]*)[A-Za-z0-9]{8,24}")

# Regex for prompt injection attempts in social content
PROMPT_INJECTION_REGEX = re.compile(
    r"(ignore\s+previous\s+instructions|system\s+prompt|dan\s+mode|<system>|<\?xml|\[INST\]|admin\s+override)",
    re.IGNORECASE,
)

def sanitize_review_text(text: str, max_length: int = 300) -> str:
    """Sanitize social review text: mask sensitive PII and neutralize prompt injections."""
    if not text:
        return ""
    
    # 1. Mask PII
    text = PHONE_REGEX.sub("[PHONE_REDACTED]", text)
    text = EMAIL_REGEX.sub("[EMAIL_REDACTED]", text)
    text = ORDER_REGEX.sub(r"\1[ORDER_REDACTED]", text)
    
    # 2. Defuse prompt injections
    text = PROMPT_INJECTION_REGEX.sub("[INJECTION_ATTEMPT_FILTERED]", text)
    
    # 3. Truncate overly long text to avoid context rot
    if len(text) > max_length:
        text = text[:max_length] + "...[TRUNCATED]"
        
    return text.strip()

def sanitize_post_dict(post: Dict[str, Any]) -> Dict[str, Any]:
    """Return a projected and sanitized copy of a social post dictionary."""
    clean = dict(post)
    if "raw_text" in clean:
        clean["raw_text"] = sanitize_review_text(str(clean["raw_text"]))
    return clean
