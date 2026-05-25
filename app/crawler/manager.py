"""
爬虫管理器 — CrawlerManager
----------------------------
负责：
1. 注册/管理所有平台爬虫
2. 检查爬虫开关（crawler_configs.is_enabled）
3. 依次运行爬虫（避免并发限流）
4. 失败时告警通知管理员
5. 记录采集日志
"""

from datetime import datetime, timezone
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crawler.base import BaseCrawler, RawItem
from app.models.crawl_log import CrawlLog, CrawlStatus
from app.models.crawler_config import CrawlerConfig
from app.utils.logger import logger


class CrawlerManager:
    """
    爬虫管理器

    用法：
        manager = CrawlerManager()
        manager.register(AmiamiCrawler())
        results = await manager.run_all(db)
    """

    def __init__(self):
        self._crawlers: Dict[str, BaseCrawler] = {}

    def register(self, crawler: BaseCrawler) -> None:
        """注册一个爬虫实例"""
        self._crawlers[crawler.platform_name] = crawler
        logger.info(f"[爬虫管理器] 注册爬虫: {crawler.platform_name}")

        # 首次注册时确保 crawler_configs 里有记录
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                return
        except RuntimeError:
            pass

    def get(self, name: str) -> BaseCrawler | None:
        """按平台名获取爬虫"""
        return self._crawlers.get(name)

    def list_platforms(self) -> List[str]:
        """列出所有已注册的平台"""
        return list(self._crawlers.keys())

    async def _is_enabled(self, db: AsyncSession, name: str) -> bool:
        """检查爬虫是否启用"""
        result = await db.execute(
            select(CrawlerConfig).where(CrawlerConfig.crawler_name == name)
        )
        config = result.scalar_one_or_none()
        if config is None:
            # 首次运行：自动创建配置记录，默认启用
            config = CrawlerConfig(crawler_name=name, is_enabled=True)
            db.add(config)
            await db.flush()
            return True
        return config.is_enabled

    async def _alert_admin(self, db: AsyncSession, crawler_name: str, error: str) -> None:
        """爬虫失败时通知管理员"""
        try:
            from app.models.notification import NotificationStatus, PushNotification
            from app.models.admin import Admin

            admin_result = await db.execute(select(Admin))
            admins = admin_result.scalars().all()

            for admin in admins:
                if admin.can_manage_intelligence or admin.is_super_admin:
                    alert = PushNotification(
                        user_id=admin.user_id,
                        title=f"[爬虫告警] {crawler_name} 采集失败",
                        body=f"错误: {error[:200]}\n时间: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}\n请检查爬虫配置或网站是否改版。",
                        status=NotificationStatus.PENDING,
                    )
                    db.add(alert)
        except Exception as e:
            logger.error(f"[爬虫管理器] 发送告警失败: {e}")

    async def run_all(self, db: AsyncSession) -> Dict[str, List[RawItem]]:
        """
        依次运行所有已注册爬虫（检查开关）
        返回：{平台名: [原始数据列表]}
        """
        all_results: Dict[str, List[RawItem]] = {}

        for name, crawler in self._crawlers.items():
            # 检查开关
            if not await self._is_enabled(db, name):
                logger.info(f"[爬虫管理器] {name} 已关闭，跳过")
                continue

            logger.info(f"[爬虫管理器] 开始采集: {name}")

            log = CrawlLog(
                source=name,
                status=CrawlStatus.RUNNING,
                started_at=datetime.now(timezone.utc),
            )
            db.add(log)
            await db.flush()

            try:
                items = await crawler.fetch()

                valid_items = []
                for item in items:
                    if await crawler.validate(item):
                        valid_items.append(item)

                log.status = CrawlStatus.SUCCESS
                log.items_found = len(items)
                log.items_new = len(valid_items)
                log.completed_at = datetime.now(timezone.utc)
                all_results[name] = valid_items
                logger.info(f"[爬虫管理器] {name} 完成: {len(items)}条, 有效{len(valid_items)}条")

            except Exception as e:
                log.status = CrawlStatus.FAILED
                log.error_message = str(e)[:500]
                log.completed_at = datetime.now(timezone.utc)
                all_results[name] = []
                logger.error(f"[爬虫管理器] {name} 失败: {e}")
                # 告警管理员
                await self._alert_admin(db, name, str(e))

            await db.flush()

        return all_results

    async def run_one(self, name: str, db: AsyncSession) -> List[RawItem]:
        """运行指定爬虫"""
        crawler = self._crawlers.get(name)
        if not crawler:
            raise ValueError(f"未注册的爬虫: {name}")
        if not await self._is_enabled(db, name):
            logger.info(f"[爬虫管理器] {name} 已关闭")
            return []
        try:
            items = await crawler.fetch()
            return [i for i in items if await crawler.validate(i)]
        except Exception as e:
            await self._alert_admin(db, name, str(e))
            raise


# 全局实例
crawler_manager = CrawlerManager()

# 注册 AmiAmi 爬虫
from app.crawler.amiami import AmiamiCrawler
crawler_manager.register(AmiamiCrawler(headless_mode=False))

# Demo 数据已注释，正式上线用真实爬虫
# from app.crawler.demo import DemoCrawler
# crawler_manager.register(DemoCrawler())


