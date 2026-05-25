"""
爬虫流程
-------
编排：爬虫运行 -> AI 解析 -> 草稿入库。
"""

from sqlalchemy.ext.asyncio import AsyncSession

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
    raw_items, log_id = await crawler_service.run_crawler_once(db, crawler_name)
    if not raw_items:
        return {
            "crawler_name": crawler_name,
            "raw_count": 0,
            "saved_count": 0,
            "preview": [],
        }

    saved = await parse_and_save_batch(db, raw_items)
    await crawler_service.update_log_new_count(db, log_id, len(saved))
    return {
        "crawler_name": crawler_name,
        "raw_count": len(raw_items),
        "saved_count": len(saved),
        "preview": _preview(saved),
    }
