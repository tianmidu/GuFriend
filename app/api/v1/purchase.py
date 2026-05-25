"""
帮抢接口 — 用户提交和管理员处理
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    ensure_admin_permission,
    get_current_user,
    get_db,
)
from app.core.exceptions import ForbiddenException
from app.models.user import User
from app.schemas.purchase import PurchaseCreate, PurchaseResponse, PurchaseStatusUpdate
from app.services import purchase_service

router = APIRouter(tags=["帮抢"])


@router.post("/", response_model=PurchaseResponse, summary="提交帮抢请求")
async def create_purchase(
    req: PurchaseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """用户提交帮抢登记"""
    result = await purchase_service.create_request(
        db, current_user,
        product_name=req.product_name,
        contact_info=req.contact_info,
        product_url=req.product_url,
        quantity=req.quantity,
        notes=req.notes,
        intelligence_id=req.intelligence_id,
    )
    return PurchaseResponse.model_validate(result)


@router.get("/", response_model=list[PurchaseResponse], summary="我的帮抢记录")
async def list_my_purchases(
    status: str | None = Query(default=None, description="管理员可按状态筛选"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """普通用户获取自己的帮抢记录；帮抢管理员获取全部记录。"""
    try:
        await ensure_admin_permission(db, current_user, "purchase")
        items = await purchase_service.list_all_requests(db, status=status)
    except ForbiddenException:
        items = await purchase_service.list_user_requests(db, current_user)
    return [PurchaseResponse.model_validate(i) for i in items]


@router.get("/{req_id}", response_model=PurchaseResponse, summary="帮抢详情")
async def get_purchase(
    req_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """查看单条帮抢请求详情"""
    req = await purchase_service.get_request(db, req_id)
    if req.user_id != current_user.id:
        await ensure_admin_permission(db, current_user, "purchase")
    return PurchaseResponse.model_validate(req)


@router.patch("/{req_id}", response_model=PurchaseResponse, summary="更新帮抢状态")
async def update_purchase_status(
    req_id: str,
    body: PurchaseStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """管理员修改帮抢状态；普通用户只能取消自己的待处理请求。"""
    try:
        await ensure_admin_permission(db, current_user, "purchase")
    except ForbiddenException:
        existing = await purchase_service.get_request(db, req_id)
        if existing.user_id != current_user.id:
            raise ForbiddenException("不能修改他人的帮抢请求")
        current_status = getattr(existing.status, "value", existing.status)
        if current_status != "pending" or body.status != "cancelled":
            raise ForbiddenException("只能取消自己的待处理帮抢请求")

    req = await purchase_service.update_request_status(
        db, req_id, body.status, body.admin_notes
    )
    return PurchaseResponse.model_validate(req)
