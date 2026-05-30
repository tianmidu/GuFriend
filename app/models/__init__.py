"""
数据库模型包
-----------
导入所有模型，确保 Alembic 能检测到所有表。
"""

from app.models.admin import Admin, AdminRole
from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.crawl_log import CrawlLog, CrawlStatus
from app.models.crawler_config import CrawlerConfig
from app.models.crawler_keyword import CrawlerKeyword
from app.models.community import Circle, Post
from app.models.intelligence import (
    IntelEventType,
    IntelSource,
    IntelStatus,
    IntelligenceItem,
)
from app.models.notification import (
    DevicePlatform,
    NotificationStatus,
    PushNotification,
    UserDevice,
)
from app.models.purchase_request import PurchaseRequest, PurchaseStatus
from app.models.subscription import Subscription, SubscriptionType
from app.models.user import User

# 所有模型注册表 — Alembic 通过 Base.metadata 发现此列表
__all__ = [
    # Base
    "Base",
    "UUIDMixin",
    "TimestampMixin",
    # 用户
    "User",
    # 订阅
    "Subscription",
    "SubscriptionType",
    # 情报
    "IntelSource",
    "IntelligenceItem",
    "IntelEventType",
    "IntelStatus",
    # 设备 & 推送
    "UserDevice",
    "PushNotification",
    "DevicePlatform",
    "NotificationStatus",
    # 帮抢
    "PurchaseRequest",
    "PurchaseStatus",
    # 管理员
    "Admin",
    "AdminRole",
    # 采集日志
    "CrawlLog",
    "CrawlStatus",
    "CrawlerConfig",
    "CrawlerKeyword",
    # 社区
    "Circle",
    "Post",
]
