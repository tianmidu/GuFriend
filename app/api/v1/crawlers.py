"""Crawler management API."""

import asyncio

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin_permission
from app.schemas.crawler import (
    CrawlLogResponse,
    CrawlerActionResponse,
    CrawlerConfigResponse,
    CrawlerConfigUpdate,
    CrawlerKeywordCreate,
    CrawlerKeywordResponse,
    CrawlerRunResponse,
)
from app.services import crawler_service
from app.utils.logger import logger
from app.workflows import crawler_workflow

router = APIRouter(tags=["crawler"])


@router.get("/keywords", response_model=list[CrawlerKeywordResponse], summary="搜索关键词")
async def list_crawler_keywords(
    crawler_name: str | None = Query(default=None),
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """List keywords the crawler will search."""
    return await crawler_service.list_search_keywords(db, crawler_name=crawler_name)


@router.post("/keywords", response_model=CrawlerKeywordResponse, summary="新增搜索关键词")
async def add_crawler_keyword(
    req: CrawlerKeywordCreate,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """Add an admin-managed crawler keyword."""
    row = await crawler_service.add_manual_keyword(db, req.crawler_name, req.keyword)
    await db.commit()
    return CrawlerKeywordResponse(
        id=row.id,
        crawler_name=row.crawler_name,
        keyword=row.keyword,
        source_type="manual",
        created_at=row.created_at,
    )


@router.delete("/keywords/{keyword_id}", summary="删除搜索关键词")
async def delete_crawler_keyword(
    keyword_id: str,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """Delete an admin-managed crawler keyword."""
    await crawler_service.delete_manual_keyword(db, keyword_id)
    await db.commit()
    return {"detail": "deleted"}


@router.get("/", response_model=list[CrawlerConfigResponse], summary="爬虫配置列表")
async def list_crawlers(
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """List crawler configs."""
    return await crawler_service.list_configs(db)


@router.patch("/{crawler_name}", response_model=CrawlerConfigResponse, summary="更新爬虫配置")
async def update_crawler(
    crawler_name: str,
    req: CrawlerConfigUpdate,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """Update crawler enable switch or interval."""
    config = await crawler_service.update_config(
        db,
        crawler_name,
        is_enabled=req.is_enabled,
        interval_minutes=req.interval_minutes,
    )
    await db.commit()
    return CrawlerConfigResponse.model_validate(config)


@router.post("/{crawler_name}/run", response_model=CrawlerRunResponse, summary="立即运行爬虫")
async def run_crawler_now(
    crawler_name: str,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """Run crawler synchronously and save new drafts."""
    return await crawler_workflow.run_crawler_to_drafts(db, crawler_name)


@router.post("/{crawler_name}/run-background", response_model=CrawlerActionResponse, summary="后台运行爬虫")
async def run_crawler_background(
    crawler_name: str,
    _admin=Depends(require_admin_permission("intel")),
):
    """Start crawler in background."""
    if crawler_service.is_running(crawler_name):
        return CrawlerActionResponse(
            crawler_name=crawler_name,
            accepted=False,
            message="爬虫正在运行",
        )

    async def runner():
        try:
            await crawler_workflow.run_crawler_to_drafts_in_new_session(crawler_name)
        except Exception as e:
            logger.error(f"[爬虫] 后台任务失败 {crawler_name}: {e}")

    asyncio.create_task(runner())
    return CrawlerActionResponse(
        crawler_name=crawler_name,
        accepted=True,
        message="爬虫已开始后台运行",
    )


@router.post("/{crawler_name}/stop", response_model=CrawlerActionResponse, summary="停止爬虫")
async def stop_crawler(
    crawler_name: str,
    _admin=Depends(require_admin_permission("intel")),
):
    """Ask a running crawler to stop."""
    was_running = crawler_service.request_stop(crawler_name)
    return CrawlerActionResponse(
        crawler_name=crawler_name,
        accepted=was_running,
        message="已请求停止" if was_running else "当前没有运行中的爬虫",
    )


@router.delete("/logs", summary="清空采集日志")
async def clear_crawl_logs(
    source: str | None = Query(default=None, description="可选，按爬虫来源清空"),
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """Clear crawl logs."""
    deleted = await crawler_service.clear_logs(db, source=source)
    await db.commit()
    return {"deleted": deleted}


@router.get("/logs/recent", response_model=list[CrawlLogResponse], summary="最近采集日志")
async def list_crawl_logs(
    limit: int = Query(default=20, ge=1, le=100),
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """List recent crawl logs."""
    return await crawler_service.list_logs(db, limit=limit)
