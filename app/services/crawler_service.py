"""
爬虫管理服务
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.crawler.manager import crawler_manager
from app.domain.crawler import RawItem
from app.models.admin import Admin
from app.models.crawl_log import CrawlLog, CrawlStatus
from app.models.crawler_config import CrawlerConfig
from app.models.notification import NotificationStatus, PushNotification
from app.utils.logger import logger


async def ensure_configs(db: AsyncSession) -> None:
    """确保已注册爬虫都有配置记录。"""
    for name in crawler_manager.list_platforms():
        result = await db.execute(
            select(CrawlerConfig).where(CrawlerConfig.crawler_name == name)
        )
        if result.scalar_one_or_none() is None:
            db.add(CrawlerConfig(crawler_name=name, is_enabled=True, interval_minutes=30))
    await db.flush()


async def list_configs(db: AsyncSession) -> list[CrawlerConfig]:
    """列出爬虫配置。"""
    await ensure_configs(db)
    result = await db.execute(
        select(CrawlerConfig).order_by(CrawlerConfig.crawler_name.asc())
    )
    return list(result.scalars().all())


async def update_config(
    db: AsyncSession,
    crawler_name: str,
    is_enabled: bool | None = None,
    interval_minutes: int | None = None,
) -> CrawlerConfig:
    """更新爬虫开关或间隔。"""
    await ensure_configs(db)
    result = await db.execute(
        select(CrawlerConfig).where(CrawlerConfig.crawler_name == crawler_name)
    )
    config = result.scalar_one_or_none()
    if not config:
        raise NotFoundException("爬虫不存在")

    if is_enabled is not None:
        config.is_enabled = is_enabled
    if interval_minutes is not None:
        config.interval_minutes = interval_minutes
    await db.flush()
    return config


async def should_run(db: AsyncSession, crawler_name: str) -> bool:
    """判断爬虫是否到达运行时间。"""
    await ensure_configs(db)
    result = await db.execute(
        select(CrawlerConfig).where(CrawlerConfig.crawler_name == crawler_name)
    )
    config = result.scalar_one_or_none()
    if not config or not config.is_enabled:
        return False

    result = await db.execute(
        select(CrawlLog)
        .where(CrawlLog.source == crawler_name)
        .order_by(CrawlLog.started_at.desc())
        .limit(1)
    )
    last_log = result.scalar_one_or_none()
    if not last_log or not last_log.started_at:
        return True

    elapsed = (datetime.now(timezone.utc) - last_log.started_at).total_seconds()
    return elapsed >= config.interval_minutes * 60


async def run_crawler_once(db: AsyncSession, crawler_name: str) -> tuple[list[RawItem], str | None]:
    """按配置运行一次爬虫，并记录采集日志。"""
    if crawler_name not in crawler_manager.list_platforms():
        raise BadRequestException(f"未注册的爬虫: {crawler_name}")

    await ensure_configs(db)
    result = await db.execute(
        select(CrawlerConfig).where(CrawlerConfig.crawler_name == crawler_name)
    )
    config = result.scalar_one_or_none()
    if config and not config.is_enabled:
        logger.info(f"[爬虫服务] {crawler_name} 已关闭")
        return [], None

    log = CrawlLog(
        source=crawler_name,
        status=CrawlStatus.RUNNING,
        started_at=datetime.now(timezone.utc),
    )
    db.add(log)
    await db.flush()

    try:
        run_result = await crawler_manager.run_one(crawler_name)
        log.status = CrawlStatus.SUCCESS
        log.items_found = run_result.items_found
        log.items_new = 0
        log.completed_at = datetime.now(timezone.utc)
        await db.flush()
        return run_result.valid_items, str(log.id)
    except Exception as e:
        log.status = CrawlStatus.FAILED
        log.error_message = str(e)[:500]
        log.completed_at = datetime.now(timezone.utc)
        await create_crawler_alert(db, crawler_name, str(e))
        await db.flush()
        raise


async def create_crawler_alert(db: AsyncSession, crawler_name: str, error: str) -> None:
    """爬虫失败时创建管理员告警通知。"""
    result = await db.execute(select(Admin))
    admins = result.scalars().all()
    for admin in admins:
        if admin.is_super_admin or admin.can_manage_intelligence:
            db.add(PushNotification(
                user_id=admin.user_id,
                title=f"[爬虫告警] {crawler_name} 采集失败",
                body=f"错误: {error[:200]}\n时间: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}",
                status=NotificationStatus.PENDING,
            ))


async def update_log_new_count(db: AsyncSession, log_id: str | None, items_new: int) -> None:
    """更新采集日志中的实际新增入库数量。"""
    if not log_id:
        return
    result = await db.execute(select(CrawlLog).where(CrawlLog.id == log_id))
    log = result.scalar_one_or_none()
    if log:
        log.items_new = items_new
        await db.flush()


async def list_logs(db: AsyncSession, limit: int = 20) -> list[CrawlLog]:
    """列出最近采集日志。"""
    result = await db.execute(
        select(CrawlLog).order_by(CrawlLog.started_at.desc()).limit(limit)
    )
    return list(result.scalars().all())
