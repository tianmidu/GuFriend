"""
情报接口 — 情报流查询、详情、管理
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    ensure_admin_permission,
    get_db,
    get_optional_current_user,
    require_admin_permission,
)
from app.models.intelligence import IntelStatus
from app.models.user import User
from app.schemas.intelligence import (
    AmiAmiHtmlImportRequest,
    AmiAmiHtmlImportResponse,
    IntelligenceCreateRequest,
    IntelligenceListResponse,
    IntelligenceResponse,
    IntelligenceUpdateRequest,
)
from app.services import intelligence_service

router = APIRouter(tags=["情报"])


@router.post("/", response_model=IntelligenceResponse, summary="手动导入情报")
async def create_intelligence(
    req: IntelligenceCreateRequest,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """管理员手动录入情报，保存为草稿。"""
    item = await intelligence_service.create_manual_intelligence(db, req)
    return IntelligenceResponse.model_validate(item)


@router.post("/import/amiami-html", response_model=AmiAmiHtmlImportResponse, summary="从 AmiAmi HTML 批量导入")
async def import_amiami_html(
    req: AmiAmiHtmlImportRequest,
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """管理员粘贴已手动打开的 AmiAmi 页面 HTML，批量保存为草稿情报。"""
    items, skipped_count = await intelligence_service.import_amiami_html_as_drafts(db, req)
    return AmiAmiHtmlImportResponse(
        created_count=len(items),
        skipped_count=skipped_count,
        items=[IntelligenceResponse.model_validate(item) for item in items],
    )


@router.get("/", response_model=IntelligenceListResponse, summary="情报列表")
async def list_intelligence(
    status: str = Query(default="published", description="情报状态: draft/published/archived"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页数量"),
    sort_by: str = Query(
        default="created_at",
        description="排序字段: created_at/release_time/source",
    ),
    sort_order: str = Query(default="desc", description="排序方向: asc/desc"),
    current_user: User | None = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    分页查询情报列表

    默认只返回已发布(published)的情报。
    管理员可通过 status=draft 查看待审核情报。
    """
    if status != IntelStatus.PUBLISHED.value:
        if current_user is None:
            from app.core.exceptions import UnauthorizedException

            raise UnauthorizedException("查看非公开情报需要登录")
        await ensure_admin_permission(db, current_user, "intel")

    items = await intelligence_service.list_intelligence(
        db,
        status=status,
        limit=page_size,
        offset=(page - 1) * page_size,
        sort_by=sort_by,
        sort_order=sort_order,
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
    _admin=Depends(require_admin_permission("intel")),
    db: AsyncSession = Depends(get_db),
):
    """
    管理员修改情报信息（标题、分类、状态等）
    """
    item = await intelligence_service.update_intelligence(db, item_id, req)
    return IntelligenceResponse.model_validate(item)
