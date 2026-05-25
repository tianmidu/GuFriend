"""
爬虫领域对象
-----------
这里放跨 crawler / ai / workflow 共用的数据结构，不绑定具体实现。
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class RawItem:
    """外部平台采集到的原始情报。"""

    platform: str
    source_url: str
    title: str
    content: str
    images: List[str] = field(default_factory=list)
    author: str = ""
    published_at: datetime | None = None


@dataclass
class CrawlerRunResult:
    """Result of a crawler fetch before and after validation."""

    platform: str
    items_found: int
    valid_items: List[RawItem] = field(default_factory=list)
