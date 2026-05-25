"""
订阅接口 — 用户订阅管理（CRUD）
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionResponse,
    SubscriptionUpdate,
)
from app.services import subscription_service

router = APIRouter(tags=["订阅"])


@router.get("/", response_model=list[SubscriptionResponse], summary="我的订阅")
async def list_my_subscriptions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户的所有订阅"""
    subs = await subscription_service.list_subscriptions(db, current_user)
    return [SubscriptionResponse.model_validate(s) for s in subs]


@router.post("/", response_model=SubscriptionResponse, summary="新增订阅")
async def create_subscription(
    req: SubscriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    新增一条订阅

    请求示例：
    - {"sub_type": "ip", "sub_value": "原神"}
    - {"sub_type": "character", "sub_value": "芙宁娜"}
    - {"sub_type": "shop", "sub_value": "米哈游旗舰店"}
    - {"sub_type": "keyword", "sub_value": "生日系列"}
    """
    sub = await subscription_service.create_subscription(
        db,
        current_user,
        req.sub_type,
        req.sub_value,
        time_start=req.time_start,
        time_end=req.time_end,
    )
    return SubscriptionResponse.model_validate(sub)


@router.patch("/{sub_id}", response_model=SubscriptionResponse, summary="修改订阅")
async def update_subscription(
    sub_id: str,
    req: SubscriptionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """启用或禁用一条订阅"""
    sub = await subscription_service.update_subscription(
        db, current_user, sub_id, req.is_active
    )
    return SubscriptionResponse.model_validate(sub)


@router.delete("/{sub_id}", summary="删除订阅")
async def delete_subscription(
    sub_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """删除一条订阅"""
    await subscription_service.delete_subscription(db, current_user, sub_id)
    return {"detail": "已删除"}
