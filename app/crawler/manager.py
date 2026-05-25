"""
爬虫管理器
----------
对接层注册和运行具体爬虫，不处理数据库、日志、告警或入库流程。
"""

from typing import Dict, List

from app.core.exceptions import BadRequestException
from app.crawler.base import BaseCrawler
from app.domain.crawler import CrawlerRunResult
from app.utils.logger import logger


class CrawlerManager:
    """注册并运行平台爬虫。"""

    def __init__(self):
        self._crawlers: Dict[str, BaseCrawler] = {}

    def register(self, crawler: BaseCrawler) -> None:
        """注册一个爬虫实例。"""
        self._crawlers[crawler.platform_name] = crawler
        logger.info(f"[爬虫管理器] 注册爬虫: {crawler.platform_name}")

    def get(self, name: str) -> BaseCrawler | None:
        """按平台名获取爬虫。"""
        return self._crawlers.get(name)

    def list_platforms(self) -> List[str]:
        """列出所有已注册平台。"""
        return list(self._crawlers.keys())

    async def run_one(self, name: str) -> CrawlerRunResult:
        """运行指定爬虫并返回采集结果。"""
        crawler = self._crawlers.get(name)
        if not crawler:
            raise BadRequestException(f"未注册的爬虫: {name}")

        logger.info(f"[爬虫管理器] 开始采集: {name}")
        items = await crawler.fetch()
        valid_items = [item for item in items if await crawler.validate(item)]
        logger.info(f"[爬虫管理器] {name} 完成: {len(items)}条, 有效{len(valid_items)}条")
        return CrawlerRunResult(
            platform=name,
            items_found=len(items),
            valid_items=valid_items,
        )

    async def run_all(self) -> Dict[str, CrawlerRunResult]:
        """依次运行所有已注册爬虫。"""
        results: Dict[str, CrawlerRunResult] = {}
        for name in self._crawlers:
            try:
                results[name] = await self.run_one(name)
            except Exception as e:
                logger.error(f"[爬虫管理器] {name} 失败: {e}")
                results[name] = CrawlerRunResult(
                    platform=name,
                    items_found=0,
                    valid_items=[],
                )
        return results


crawler_manager = CrawlerManager()

from app.crawler.amiami import AmiamiCrawler

crawler_manager.register(AmiamiCrawler(headless_mode=False))
