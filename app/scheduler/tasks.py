"""
定时任务
--------
后台自动执行爬虫采集、AI解析、入库、匹配。

启动方式：在 main.py 的 lifespan 中调用 start_scheduler()。
"""

import asyncio

from app.crawler.manager import crawler_manager
from app.core.database import async_session_factory
from app.services.intelligence_service import parse_and_save_batch
from app.utils.logger import logger

# 全局运行状态
_running = False
_task = None


async def _crawl_loop():
    """后台循环：每 30 秒检查一次是否有爬虫到了运行时间"""
    while _running:
        try:
            async with async_session_factory() as db:
                for name in crawler_manager.list_platforms():
                    should_run = await _check_interval(db, name)
                    if should_run:
                        logger.info(f"[定时] 触发爬虫: {name}")
                        try:
                            raw = await crawler_manager.run_one(name, db)
                            if raw:
                                saved = await parse_and_save_batch(db, raw)
                                await db.commit()
                                # 自动发布
                                from app.services.intelligence_service import update_intelligence_status
                                from app.models.intelligence import IntelStatus
                                for item in saved:
                                    try:
                                        await update_intelligence_status(
                                            db, str(item.id), IntelStatus.PUBLISHED
                                        )
                                    except Exception:
                                        pass
                                await db.commit()
                                logger.info(f"[定时] {name} 新增 {len(saved)} 条情报")
                        except Exception as e:
                            logger.error(f"[定时] {name} 失败: {e}")
        except Exception as e:
            logger.error(f"[定时] 轮询异常: {e}")

        await asyncio.sleep(30)  # 每 30 秒检查一次


async def _check_interval(db, name: str) -> bool:
    """检查爬虫是否到了运行时间"""
    from sqlalchemy import select
    from datetime import datetime, timezone
    from app.models.crawler_config import CrawlerConfig
    from app.models.crawl_log import CrawlLog

    result = await db.execute(
        select(CrawlerConfig).where(CrawlerConfig.crawler_name == name)
    )
    cfg = result.scalar_one_or_none()
    if not cfg or not cfg.is_enabled:
        return False

    # 查上次运行时间
    result = await db.execute(
        select(CrawlLog).where(CrawlLog.source == name).order_by(CrawlLog.started_at.desc()).limit(1)
    )
    last_log = result.scalar_one_or_none()
    if last_log and last_log.started_at:
        elapsed = (datetime.now(timezone.utc) - last_log.started_at).total_seconds()
        return elapsed >= cfg.interval_minutes * 60

    # 从未运行过 → 立即运行
    return True


async def start_scheduler():
    """启动后台定时任务"""
    global _running, _task
    if _running:
        return
    _running = True
    _task = asyncio.create_task(_crawl_loop())
    logger.info("[定时器] 后台爬虫调度已启动")


async def stop_scheduler():
    """停止后台定时任务"""
    global _running
    _running = False
    logger.info("[定时器] 已停止")
