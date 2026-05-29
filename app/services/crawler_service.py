"""Crawler service.

This layer owns crawler configuration, run logs, stop flags, keyword selection,
and runtime error translation. API routes stay thin, while concrete crawlers only
focus on collecting external data.
"""

import asyncio
import sys
import threading
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, BadRequestException, NotFoundException
from app.crawler.manager import crawler_manager
from app.domain.crawler import CrawlerRunResult, RawItem
from app.models.admin import Admin
from app.models.crawl_log import CrawlLog, CrawlStatus
from app.models.crawler_config import CrawlerConfig
from app.models.crawler_keyword import CrawlerKeyword
from app.models.notification import NotificationStatus, PushNotification
from app.services.subscription_service import list_active_search_keywords
from app.utils.ids import parse_uuid
from app.utils.logger import logger

_crawler_locks: dict[str, asyncio.Lock] = {}
_crawler_stop_flags: dict[str, threading.Event] = {}


def _crawler_lock(crawler_name: str) -> asyncio.Lock:
    if crawler_name not in _crawler_locks:
        _crawler_locks[crawler_name] = asyncio.Lock()
    return _crawler_locks[crawler_name]


def _crawler_stop_flag(crawler_name: str) -> threading.Event:
    if crawler_name not in _crawler_stop_flags:
        _crawler_stop_flags[crawler_name] = threading.Event()
    return _crawler_stop_flags[crawler_name]


def request_stop(crawler_name: str) -> bool:
    if crawler_name not in crawler_manager.list_platforms():
        raise BadRequestException(f"未注册的爬虫: {crawler_name}")
    _crawler_stop_flag(crawler_name).set()
    return _crawler_lock(crawler_name).locked()


def is_running(crawler_name: str) -> bool:
    return _crawler_lock(crawler_name).locked()


async def ensure_configs(db: AsyncSession) -> None:
    """Ensure every registered crawler has a config row."""
    for name in crawler_manager.list_platforms():
        result = await db.execute(
            select(CrawlerConfig).where(CrawlerConfig.crawler_name == name)
        )
        if result.scalar_one_or_none() is None:
            db.add(CrawlerConfig(crawler_name=name, is_enabled=True, interval_minutes=30))
    await db.flush()


async def list_configs(db: AsyncSession) -> list[CrawlerConfig]:
    """List crawler configs. This must not touch crawl log fields."""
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
    """Update crawler config with a short SQLite busy retry."""
    for attempt in range(3):
        try:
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
            await db.refresh(config)
            return config
        except OperationalError as e:
            if "database is locked" not in str(e).lower() or attempt == 2:
                raise BadRequestException("数据库正忙，请稍后重试") from e
            await db.rollback()
            await asyncio.sleep(0.2 * (attempt + 1))

    raise BadRequestException("数据库正忙，请稍后重试")


async def list_search_keywords(db: AsyncSession, crawler_name: str | None = None) -> list[dict]:
    """List effective crawler keywords from subscriptions and admin entries."""
    subscription_keywords = await list_active_search_keywords(db)
    manual_stmt = select(CrawlerKeyword).order_by(CrawlerKeyword.created_at.desc())
    if crawler_name:
        manual_stmt = manual_stmt.where(CrawlerKeyword.crawler_name == crawler_name)
    manual_rows = list((await db.execute(manual_stmt)).scalars().all())

    rows: list[dict] = []
    seen: set[tuple[str, str]] = set()
    subscription_target = crawler_name or "all"

    for keyword in subscription_keywords:
        value = keyword.strip()
        key = (subscription_target, value.casefold())
        if not value or key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "id": None,
                "crawler_name": subscription_target,
                "keyword": value,
                "source_type": "subscription",
                "created_at": None,
            }
        )

    for row in manual_rows:
        value = row.keyword.strip()
        key = (row.crawler_name, value.casefold())
        if not value or key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "id": row.id,
                "crawler_name": row.crawler_name,
                "keyword": value,
                "source_type": "manual",
                "created_at": row.created_at,
            }
        )
    return rows


async def add_manual_keyword(
    db: AsyncSession,
    crawler_name: str,
    keyword: str,
) -> CrawlerKeyword:
    value = keyword.strip()
    if not value:
        raise BadRequestException("关键词不能为空")
    if crawler_name not in crawler_manager.list_platforms():
        raise BadRequestException(f"未注册的爬虫: {crawler_name}")

    result = await db.execute(
        select(CrawlerKeyword).where(
            CrawlerKeyword.crawler_name == crawler_name,
            CrawlerKeyword.keyword == value,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    row = CrawlerKeyword(crawler_name=crawler_name, keyword=value)
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return row


async def delete_manual_keyword(db: AsyncSession, keyword_id: str) -> None:
    uid = parse_uuid(keyword_id, "关键词ID")
    result = await db.execute(select(CrawlerKeyword).where(CrawlerKeyword.id == uid))
    row = result.scalar_one_or_none()
    if not row:
        raise NotFoundException("关键词不存在")
    await db.delete(row)
    await db.flush()


async def should_run(db: AsyncSession, crawler_name: str) -> bool:
    """Return whether scheduled crawling should run for this crawler."""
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

    started_at = last_log.started_at
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    elapsed = (datetime.now(timezone.utc) - started_at).total_seconds()
    return elapsed >= config.interval_minutes * 60


async def run_crawler_once(
    db: AsyncSession,
    crawler_name: str,
    respect_enabled: bool = True,
) -> tuple[list[RawItem], str | None]:
    """Run one crawler and return valid raw items. Kept for compatibility."""
    items: list[RawItem] = []

    async def collect_batch(batch: list[RawItem], _log_id=None) -> None:
        items.extend(batch)

    _, log_id = await run_crawler_in_batches(
        db,
        crawler_name,
        batch_size=10**9,
        on_batch=collect_batch,
        respect_enabled=respect_enabled,
    )
    return items, log_id


async def run_crawler_in_batches(
    db: AsyncSession,
    crawler_name: str,
    batch_size: int,
    on_batch,
    respect_enabled: bool = True,
) -> tuple[int, str | None]:
    """Run a crawler and process batches while it is still collecting.

    `respect_enabled=True` is for scheduled runs. Manual admin runs pass
    `False`, so a disabled scheduler does not block one-off debugging.
    """
    if crawler_name not in crawler_manager.list_platforms():
        raise BadRequestException(f"未注册的爬虫: {crawler_name}")

    lock = _crawler_lock(crawler_name)
    if lock.locked():
        raise BadRequestException(f"{crawler_name} 爬虫正在运行，请稍后再试")

    async with lock:
        _crawler_stop_flag(crawler_name).clear()
        await ensure_configs(db)
        result = await db.execute(
            select(CrawlerConfig).where(CrawlerConfig.crawler_name == crawler_name)
        )
        config = result.scalar_one_or_none()
        if respect_enabled and config and not config.is_enabled:
            logger.info(f"[爬虫服务] {crawler_name} 已关闭，定时任务跳过")
            return 0, None

        await _apply_effective_keywords(db, crawler_name)

        log = CrawlLog(
            source=crawler_name,
            status=CrawlStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
        )
        db.add(log)
        await db.flush()
        log_id = log.id
        await db.commit()
        found_progress = 0

        async def tracked_on_batch(items: list[RawItem]) -> None:
            nonlocal found_progress
            found_progress += len(items)
            await on_batch(items, str(log_id))
            progress_log = await db.get(CrawlLog, log_id)
            if progress_log:
                progress_log.items_found = found_progress
                await db.flush()
                await db.commit()

        try:
            run_result = await _run_crawler_batched(
                crawler_name,
                batch_size,
                tracked_on_batch,
                _crawler_stop_flag(crawler_name).is_set,
            )
            log = await db.get(CrawlLog, log_id)
            if log:
                log.status = (
                    CrawlStatus.STOPPED
                    if _crawler_stop_flag(crawler_name).is_set()
                    else CrawlStatus.SUCCESS
                )
                log.items_found = run_result.items_found
                log.completed_at = datetime.now(timezone.utc)
                await db.flush()
                await db.commit()
            return run_result.items_found, str(log_id)
        except AppException:
            raise
        except Exception as e:
            await db.rollback()
            reason = _crawler_failure_reason(e)
            log = await db.get(CrawlLog, log_id)
            if log:
                log.status = CrawlStatus.FAILED
                log.error_message = reason[:500]
                log.completed_at = datetime.now(timezone.utc)
            try:
                await create_crawler_alert(db, crawler_name, reason)
            except Exception as alert_error:
                logger.warning(f"[爬虫服务] 创建失败告警失败: {alert_error}")
            await db.flush()
            await db.commit()
            raise BadRequestException(reason) from e


async def _apply_effective_keywords(db: AsyncSession, crawler_name: str) -> None:
    crawler = crawler_manager.get(crawler_name)
    setter = getattr(crawler, "set_search_keywords", None) if crawler else None
    if not setter:
        return
    keywords = [
        row["keyword"]
        for row in await list_search_keywords(db, crawler_name=crawler_name)
    ]
    setter(keywords)
    logger.info(f"[爬虫服务] {crawler_name} 使用搜索关键词 {len(keywords)} 个")


async def _run_crawler_batched(crawler_name: str, batch_size: int, on_batch, should_stop):
    if not sys.platform.startswith("win"):
        return await _run_crawler_batched_current_loop(
            crawler_name, batch_size, on_batch, should_stop
        )

    main_loop = asyncio.get_running_loop()

    async def bridged_on_batch(items: list[RawItem]) -> None:
        future = asyncio.run_coroutine_threadsafe(on_batch(items), main_loop)
        future.result()

    return await asyncio.to_thread(
        _run_crawler_in_windows_thread_batched,
        crawler_name,
        batch_size,
        bridged_on_batch,
        should_stop,
    )


async def _run_crawler_batched_current_loop(
    crawler_name: str,
    batch_size: int,
    on_batch,
    should_stop=None,
) -> CrawlerRunResult:
    crawler = crawler_manager.get(crawler_name)
    if crawler is None:
        raise BadRequestException(f"未注册的爬虫: {crawler_name}")

    fetch_batches = getattr(crawler, "fetch_batches", None)
    if fetch_batches:
        return await fetch_batches(batch_size, on_batch, should_stop=should_stop)

    run_result = await crawler_manager.run_one(crawler_name)
    for index in range(0, len(run_result.valid_items), batch_size):
        await on_batch(run_result.valid_items[index:index + batch_size])
    return CrawlerRunResult(
        platform=run_result.platform,
        items_found=run_result.items_found,
        valid_items=[],
    )


def _run_crawler_in_windows_thread_batched(crawler_name: str, batch_size: int, on_batch, should_stop):
    loop = asyncio.ProactorEventLoop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(
            _run_crawler_batched_current_loop(crawler_name, batch_size, on_batch, should_stop)
        )
    finally:
        loop.run_until_complete(loop.shutdown_asyncgens())
        asyncio.set_event_loop(None)
        loop.close()


def _crawler_failure_reason(error: Exception) -> str:
    text = str(error).strip() or error.__class__.__name__
    lowered = text.lower()
    if isinstance(error, NotImplementedError):
        return "Playwright 在当前 Windows 事件循环下无法启动浏览器子进程，请重启后端后重试。"
    if "executable doesn't exist" in lowered or "playwright install" in lowered:
        return "Playwright 浏览器未安装，请运行：python -m playwright install chromium"
    if "host system is missing dependencies" in lowered:
        return "系统缺少 Playwright 浏览器运行依赖，请安装 Chromium 所需依赖后重试"
    if "timeout" in lowered:
        return f"访问目标站点超时，可能是网络、代理或站点防护导致：{text[:300]}"
    if (
        "browser page/context was closed" in lowered
        or "target page, context or browser has been closed" in lowered
        or "connection closed while reading from the driver" in lowered
    ):
        return (
            "浏览器页面在爬虫运行中被关闭。真人验证时不要关闭 Chromium 窗口；"
            "如果不是手动关闭，可能是 Chromium 崩溃或 profile 被占用。"
        )
    if "proxy" in lowered:
        return f"代理连接失败，请检查 CRAWLER_PROXY 配置：{text[:300]}"
    if "captcha" in lowered or "cloudflare" in lowered or "blocked" in lowered:
        return f"目标站点触发防护或访问被拦截：{text[:300]}"
    if "net::err" in lowered:
        return f"网络访问失败，请检查本机网络或代理：{text[:300]}"
    return f"爬虫运行失败：{text[:300]}"


async def create_crawler_alert(db: AsyncSession, crawler_name: str, error: str) -> None:
    result = await db.execute(select(Admin))
    admins = result.scalars().all()
    for admin in admins:
        if admin.is_super_admin or admin.can_manage_intelligence:
            db.add(
                PushNotification(
                    user_id=admin.user_id,
                    title=f"[爬虫告警] {crawler_name} 采集失败",
                    body=(
                        f"错误: {error[:200]}\n"
                        f"时间: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}"
                    ),
                    status=NotificationStatus.PENDING,
                )
            )


async def update_log_new_count(db: AsyncSession, log_id: str | None, items_new: int) -> None:
    if not log_id:
        return
    result = await db.execute(select(CrawlLog).where(CrawlLog.id == log_id))
    log = result.scalar_one_or_none()
    if log:
        log.items_new = items_new
        await db.flush()


async def mark_log_failed(db: AsyncSession, log_id: str | None, error: str) -> None:
    if not log_id:
        return
    result = await db.execute(select(CrawlLog).where(CrawlLog.id == log_id))
    log = result.scalar_one_or_none()
    if log:
        log.status = CrawlStatus.FAILED
        log.error_message = error[:500]
        log.completed_at = datetime.now(timezone.utc)
        await db.flush()


async def list_logs(db: AsyncSession, limit: int = 20) -> list[CrawlLog]:
    result = await db.execute(
        select(CrawlLog).order_by(CrawlLog.started_at.desc()).limit(limit)
    )
    logs = list(result.scalars().all())
    changed = False
    for log in logs:
        if log.status == CrawlStatus.RUNNING and not is_running(log.source):
            log.status = CrawlStatus.FAILED
            log.error_message = log.error_message or "后端已重启或任务中断，运行状态已失效。"
            log.completed_at = datetime.now(timezone.utc)
            changed = True
    if changed:
        await db.flush()
    return logs


async def clear_logs(db: AsyncSession, source: str | None = None) -> int:
    stmt = delete(CrawlLog)
    if source:
        stmt = stmt.where(CrawlLog.source == source)
    result = await db.execute(stmt)
    await db.flush()
    return int(result.rowcount or 0)
