"""Base data models and abstract scraper contract."""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class RawPost(BaseModel):
    """Raw post scraped from public social media before cleaning."""
    post_id: str = Field(..., description="Unique post identifier")
    platform: str = Field(..., description="Platform: 小红书 / 抖音 / 微博 / 新闻")
    publish_time: str = Field(..., description="Published timestamp string")
    author_name: str = Field("匿名用户", description="Author screen name")
    author_type: str = Field("普通用户", description="普通用户 / KOC / 头部KOL")
    raw_content: str = Field(..., description="Uncleaned raw content possibly with HTML/tags")
    likes: int = 0
    collects: int = 0
    comments: int = 0
    raw_metadata: Dict[str, Any] = Field(default_factory=dict)

class CleanedPost(BaseModel):
    """Cleaned, deduplicated, and PII-sanitized post ready for BI analysis."""
    post_id: str
    platform: str
    publish_time: str
    author_type: str
    raw_text: str
    likes: int
    collects: int
    comments: int
    is_spam: bool = False
    spam_reason: Optional[str] = None

class BaseScraper(ABC):
    """Abstract scraper class for multi-source social data ingestion."""

    @abstractmethod
    def search(self, keyword: str, limit: int = 10) -> List[RawPost]:
        """Fetch raw posts matching keyword."""
        pass
