"""
通知服务 — 创建和管理推送通知
"""

from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.intelligence import IntelligenceItem
from app.models.notification import NotificationStatus, PushNotification
from app.models.notification import UserDevice
from app.models.user import User
from app.utils.logger import logger


async def create_notifications_for_intelligence(
    db: AsyncSession,
    intelligence: IntelligenceItem,
    user_ids: List[str],
) -> int:
    """
    为一批用户创建推送通知记录

    返回：实际创建的通知数量
    """
    if not user_ids:
        return 0

    # 构建推送内容
    title = f"[{_event_label(intelligence.event_type)}] {intelligence.title[:80]}"
    body_parts = []
    if intelligence.ip_name:
        body_parts.append(f"IP: {intelligence.ip_name}")
    if intelligence.character_name:
        body_parts.append(f"角色: {intelligence.character_name}")
    if intelligence.shop_name:
        body_parts.append(f"店铺: {intelligence.shop_name}")
    if intelligence.release_time:
        body_parts.append(f"时间: {intelligence.release_time.strftime('%m月%d日 %H:%M')}")
    body = " | ".join(body_parts) if body_parts else intelligence.title[:100]

    # 批量创建通知
    count = 0
    for uid in user_ids:
        notification = PushNotification(
            user_id=uid,
            intelligence_id=intelligence.id,
            title=title,
            body=body,
            status=NotificationStatus.PENDING,
        )
        db.add(notification)
        count += 1

    logger.info(f"[通知] 为情报「{intelligence.title[:30]}」创建了 {count} 条通知")
    return count


async def list_user_notifications(
    db: AsyncSession, user: User, limit: int = 50
) -> List[PushNotification]:
    """获取用户的推送通知列表"""
    result = await db.execute(
        select(PushNotification)
        .where(PushNotification.user_id == user.id)
        .order_by(PushNotification.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def mark_as_read(db: AsyncSession, user: User, notification_id: str) -> PushNotification:
    """将通知标记为已读"""
    from app.core.exceptions import NotFoundException
    from app.utils.ids import parse_uuid

    uid = parse_uuid(notification_id, "通知ID")
    result = await db.execute(
        select(PushNotification).where(
            PushNotification.id == uid,
            PushNotification.user_id == user.id,
        )
    )
    notification = result.scalar_one_or_none()
    if not notification:
        raise NotFoundException("通知不存在")
    notification.status = NotificationStatus.READ
    await db.flush()
    return notification


async def list_pending_notifications(
    db: AsyncSession, limit: int = 100
) -> List[PushNotification]:
    """获取待发送通知。"""
    result = await db.execute(
        select(PushNotification)
        .where(PushNotification.status == NotificationStatus.PENDING)
        .limit(limit)
    )
    return list(result.scalars().all())


async def list_active_devices(db: AsyncSession, user_id: str) -> List[UserDevice]:
    """获取用户活跃设备。"""
    result = await db.execute(
        select(UserDevice).where(
            UserDevice.user_id == user_id,
            UserDevice.is_active == True,
        )
    )
    return list(result.scalars().all())


async def update_notification_status(
    db: AsyncSession,
    notification: PushNotification,
    status: NotificationStatus,
) -> PushNotification:
    """更新通知发送状态。"""
    notification.status = status
    await db.flush()
    return notification


def _event_label(event_type: str) -> str:
    """事件类型 → 中文标签"""
    labels = {
        "new_release": "新品发售",
        "restock": "补货通知",
        "collab": "联动活动",
        "popup": "快闪活动",
        "other": "情报更新",
    }
    return labels.get(event_type, "情报更新")
