"""
情报接口 — 情报流查询、详情、管理
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.intelligence import (
    IntelligenceListResponse,
    IntelligenceResponse,
    IntelligenceUpdateRequest,
)
from app.services import intelligence_service

router = APIRouter(tags=["情报"])


@router.get("/", response_model=IntelligenceListResponse, summary="情报列表")
async def list_intelligence(
    status: str = Query(default="published", description="情报状态: draft/published/archived"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """
    分页查询情报列表

    默认只返回已发布(published)的情报。
    管理员可通过 status=draft 查看待审核情报。
    """
    items = await intelligence_service.list_intelligence(
        db, status=status, limit=page_size, offset=(page - 1) * page_size
    )
    total = await intelligence_service.count_intelligence(db, status=status)

    return IntelligenceListResponse(
        items=[IntelligenceResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{item_id}", response_model=IntelligenceResponse, summary="情报详情")
async def get_intelligence(item_id: str, db: AsyncSession = Depends(get_db)):
    """查看单条情报的详细信息"""
    item = await intelligence_service.get_intelligence(db, item_id)
    return IntelligenceResponse.model_validate(item)


@router.patch("/{item_id}", response_model=IntelligenceResponse, summary="修改情报")
async def update_intelligence(
    item_id: str,
    req: IntelligenceUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    管理员修改情报信息（标题、分类、状态等）
    目前不校验管理员权限，P3 阶段加入
    """
    item = await intelligence_service.update_intelligence(db, item_id, req)
    return IntelligenceResponse.model_validate(item)
