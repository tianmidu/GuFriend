"""
爬虫管理接口
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin_permission
from app.schemas.crawler import (
    CrawlLogResponse,
    CrawlerConfigResponse,
    CrawlerConfigUpdate,
    CrawlerRunResponse,
)
from app.services import crawler_service
from app.workflows import crawler_workflow

router = APIRouter(tags=["爬虫"])


@router.get("/", response_model=list[CrawlerConfigResponse], summary="爬虫配置列表")
async def list_crawlers(
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """情报管理员查看爬虫配置。"""
    return await crawler_service.list_configs(db)


@router.patch("/{crawler_name}", response_model=CrawlerConfigResponse, summary="更新爬虫配置")
async def update_crawler(
    crawler_name: str,
    req: CrawlerConfigUpdate,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """情报管理员修改爬虫开关或间隔。"""
    return await crawler_service.update_config(
        db,
        crawler_name,
        is_enabled=req.is_enabled,
        interval_minutes=req.interval_minutes,
    )


@router.post("/{crawler_name}/run", response_model=CrawlerRunResponse, summary="立即运行爬虫")
async def run_crawler_now(
    crawler_name: str,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """情报管理员立即运行指定爬虫。"""
    return await crawler_workflow.run_crawler_to_drafts(db, crawler_name)


@router.get("/logs/recent", response_model=list[CrawlLogResponse], summary="最近采集日志")
async def list_crawl_logs(
    limit: int = Query(default=20, ge=1, le=100),
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """情报管理员查看最近采集日志。"""
    return await crawler_service.list_logs(db, limit=limit)
