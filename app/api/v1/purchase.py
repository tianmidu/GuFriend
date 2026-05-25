"""
帮抢接口 — 用户提交和管理员处理
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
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
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户的帮抢记录"""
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
    return PurchaseResponse.model_validate(req)


@router.patch("/{req_id}", response_model=PurchaseResponse, summary="更新帮抢状态")
async def update_purchase_status(
    req_id: str,
    body: PurchaseStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """管理员修改帮抢状态"""
    req = await purchase_service.update_request_status(
        db, req_id, body.status, body.admin_notes
    )
    return PurchaseResponse.model_validate(req)
