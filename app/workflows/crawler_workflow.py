"""
爬虫流程
-------
编排：爬虫运行 -> AI 解析 -> 草稿入库。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.config import settings
from app.core.database import async_session_factory
from app.services import crawler_service
from app.services.intelligence_service import parse_and_save_batch


def _preview(saved_items) -> list[dict]:
    return [
        {
            "title": item.title[:50],
            "ip": item.ip_name or "",
            "confidence": item.ai_confidence,
        }
        for item in saved_items
    ]


async def run_crawler_to_drafts(db: AsyncSession, crawler_name: str) -> dict:
    """立即运行指定爬虫，解析后保存为草稿情报。"""
    saved_total = 0
    preview: list[dict] = []

    async def save_batch(raw_items, log_id=None) -> None:
        nonlocal saved_total, preview
        saved = await parse_and_save_batch(db, raw_items)
        saved_total += len(saved)
        preview.extend(_preview(saved))
        if log_id:
            await crawler_service.update_log_new_count(db, log_id, saved_total)
        await db.commit()

    try:
        raw_count, log_id = await crawler_service.run_crawler_in_batches(
            db,
            crawler_name,
            settings.CRAWLER_SAVE_BATCH_SIZE,
            save_batch,
            respect_enabled=False,
        )
    except AppException as e:
        return _failed_result(crawler_name, e.message)
    except Exception as e:
        return _failed_result(crawler_name, f"爬虫运行失败：{str(e) or e.__class__.__name__}")

    if not raw_count:
        return {
            "crawler_name": crawler_name,
            "raw_count": 0,
            "saved_count": 0,
            "preview": [],
            "error_message": None,
        }

    await crawler_service.update_log_new_count(db, log_id, saved_total)
    await db.commit()
    return {
        "crawler_name": crawler_name,
        "raw_count": raw_count,
        "saved_count": saved_total,
        "preview": preview[:10],
        "error_message": None,
    }


def _failed_result(crawler_name: str, reason: str, raw_count: int = 0) -> dict:
    return {
        "crawler_name": crawler_name,
        "raw_count": raw_count,
        "saved_count": 0,
        "preview": [],
        "error_message": reason,
    }


async def run_crawler_to_drafts_in_new_session(crawler_name: str) -> dict:
    """Run crawler workflow with its own DB session for background tasks."""
    async with async_session_factory() as db:
        try:
            result = await run_crawler_to_drafts(db, crawler_name)
            await db.commit()
            return result
        except Exception:
            await db.rollback()
            raise
