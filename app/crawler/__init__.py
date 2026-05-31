"""
爬虫模块 — 各平台数据采集器

使用方式：
    from app.crawler.base import BaseCrawler, RawItem
    from app.crawler.demo import DemoCrawler
    from app.crawler.manager import crawler_manager

    # 注册爬虫
    crawler_manager.register(DemoCrawler())
    # 生产环境切换：crawler_manager.register(BilibiliCrawler())

    # 运行所有爬虫
    results = await crawler_manager.run_all(db)
"""
from app.crawler.amiami import AmiamiCrawler
from app.crawler.base import BaseCrawler, RawItem
from app.crawler.bilibili import BilibiliCrawler
from app.crawler.demo import DemoCrawler
from app.crawler.manager import CrawlerManager, crawler_manager

__all__ = [
    "BaseCrawler",
    "RawItem",
    "AmiamiCrawler",
    "BilibiliCrawler",
    "DemoCrawler",
    "CrawlerManager",
    "crawler_manager",
]


"""Crawler package initialization."""

# Install Playwright guard once for crawler modules. It turns anti-bot and
# temporary site error pages into readable crawler errors instead of timeouts.
from app.crawler import site_guard as _site_guard  # noqa: F401

