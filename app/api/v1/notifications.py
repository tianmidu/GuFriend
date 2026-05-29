"""
通知接口 — 查看和管理推送通知
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.notification import NotificationResponse
from app.services import notification_service

router = APIRouter(tags=["通知"])


@router.get("/", response_model=list[NotificationResponse], summary="我的通知")
async def list_notifications(
    limit: int = Query(default=50, ge=1, le=200),
    intelligence_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户的推送通知列表（最新 50 条）"""
    notifications = await notification_service.list_user_notifications(
        db,
        current_user,
        limit=limit,
        intelligence_only=intelligence_only,
    )
    return [NotificationResponse.model_validate(n) for n in notifications]


@router.patch("/{notification_id}/read", summary="标记已读")
async def mark_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """将通知标记为已读"""
    await notification_service.mark_as_read(db, current_user, notification_id)
    return {"detail": "已标记为已读"}
