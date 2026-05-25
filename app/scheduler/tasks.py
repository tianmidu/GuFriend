"""
定时任务
--------
后台自动执行爬虫采集、AI解析、入库、匹配。

启动方式：在 main.py 的 lifespan 中调用 start_scheduler()。
"""

import asyncio

from app.crawler.manager import crawler_manager
from app.core.database import async_session_factory
from app.services import crawler_service
from app.utils.logger import logger
from app.workflows import crawler_workflow, notification_workflow

# 全局运行状态
_running = False
_task = None


async def _crawl_loop():
    """后台循环：每 30 秒检查一次是否有爬虫到了运行时间"""
    while _running:
        try:
            async with async_session_factory() as db:
                for name in crawler_manager.list_platforms():
                    should_run = await crawler_service.should_run(db, name)
                    if should_run:
                        logger.info(f"[定时] 触发爬虫: {name}")
                        try:
                            result = await crawler_workflow.run_crawler_to_drafts(db, name)
                            if result["saved_count"]:
                                logger.info(
                                    f"[定时] {name} 新增 {result['saved_count']} 条草稿情报，等待管理员审核"
                                )
                            await db.commit()
                        except Exception as e:
                            await db.rollback()
                            logger.error(f"[定时] {name} 失败: {e}")

                try:
                    sent = await notification_workflow.push_pending_notifications(db)
                    if sent:
                        logger.info(f"[定时] 发送 {sent} 条待推送通知")
                    await db.commit()
                except Exception as e:
                    await db.rollback()
                    logger.error(f"[定时] 推送待发送通知失败: {e}")
        except Exception as e:
            logger.error(f"[定时] 轮询异常: {e}")

        await asyncio.sleep(30)  # 每 30 秒检查一次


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
    global _running, _task
    _running = False
    if _task and not _task.done():
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
    _task = None
    logger.info("[定时器] 已停止")
