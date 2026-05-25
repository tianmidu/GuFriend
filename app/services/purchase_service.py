"""
帮抢服务 — 帮抢登记和订单管理
"""

from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.purchase_request import PurchaseRequest, PurchaseStatus
from app.models.user import User
from app.utils.ids import parse_uuid


async def create_request(
    db: AsyncSession,
    user: User,
    product_name: str,
    contact_info: str,
    product_url: str | None = None,
    quantity: int = 1,
    notes: str | None = None,
    intelligence_id: str | None = None,
) -> PurchaseRequest:
    """用户提交帮抢请求"""
    req = PurchaseRequest(
        user_id=user.id,
        product_name=product_name,
        product_url=product_url,
        quantity=quantity,
        contact_info=contact_info,
        notes=notes,
        intelligence_id=parse_uuid(intelligence_id, "情报ID") if intelligence_id else None,
        status=PurchaseStatus.PENDING,
    )
    db.add(req)
    await db.flush()
    return req


async def list_user_requests(
    db: AsyncSession, user: User, limit: int = 50
) -> List[PurchaseRequest]:
    """获取用户的帮抢记录"""
    result = await db.execute(
        select(PurchaseRequest)
        .where(PurchaseRequest.user_id == user.id)
        .order_by(PurchaseRequest.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def list_all_requests(
    db: AsyncSession, status: str | None = None, limit: int = 100
) -> List[PurchaseRequest]:
    """管理员查询所有帮抢请求"""
    stmt = select(PurchaseRequest).order_by(PurchaseRequest.created_at.desc())
    if status:
        stmt = stmt.where(PurchaseRequest.status == status)
    stmt = stmt.limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_request(db: AsyncSession, req_id: str) -> PurchaseRequest:
    """查询单条帮抢请求"""
    uid = parse_uuid(req_id, "帮抢请求ID")
    result = await db.execute(
        select(PurchaseRequest).where(PurchaseRequest.id == uid)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise NotFoundException("帮抢请求不存在")
    return req


async def update_request_status(
    db: AsyncSession,
    req_id: str,
    status: str,
    admin_notes: str | None = None,
) -> PurchaseRequest:
    """管理员修改帮抢状态"""
    valid_statuses = {item.value for item in PurchaseStatus}
    if status not in valid_statuses:
        raise BadRequestException(f"无效的帮抢状态: {status}")

    req = await get_request(db, req_id)
    req.status = status
    if admin_notes:
        req.admin_notes = admin_notes
    await db.flush()
    return req
