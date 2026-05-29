"""Notification service."""

from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.models.intelligence import IntelligenceItem
from app.models.notification import NotificationStatus, PushNotification, UserDevice
from app.models.user import User
from app.utils.ids import parse_uuid
from app.utils.logger import logger


async def create_notifications_for_intelligence(
    db: AsyncSession,
    intelligence: IntelligenceItem,
    user_ids: List[str],
) -> int:
    """Create in-app notification rows for matched users."""
    if not user_ids:
        return 0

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

    count = 0
    seen: set[str] = set()
    for raw_uid in user_ids:
        uid_text = str(raw_uid)
        if uid_text in seen:
            continue
        seen.add(uid_text)
        notification = PushNotification(
            user_id=parse_uuid(uid_text, "用户ID"),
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
    db: AsyncSession,
    user: User,
    limit: int = 50,
    intelligence_only: bool = False,
) -> List[PushNotification]:
    stmt = select(PushNotification).where(PushNotification.user_id == user.id)
    if intelligence_only:
        stmt = stmt.where(PushNotification.intelligence_id.is_not(None))
    result = await db.execute(stmt.order_by(PushNotification.created_at.desc()).limit(limit))
    return list(result.scalars().all())


async def mark_as_read(db: AsyncSession, user: User, notification_id: str) -> PushNotification:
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
    db: AsyncSession,
    limit: int = 100,
) -> List[PushNotification]:
    result = await db.execute(
        select(PushNotification)
        .where(PushNotification.status == NotificationStatus.PENDING)
        .limit(limit)
    )
    return list(result.scalars().all())


async def list_active_devices(db: AsyncSession, user_id: str) -> List[UserDevice]:
    result = await db.execute(
        select(UserDevice).where(
            UserDevice.user_id == parse_uuid(str(user_id), "用户ID"),
            UserDevice.is_active.is_(True),
        )
    )
    return list(result.scalars().all())


async def update_notification_status(
    db: AsyncSession,
    notification: PushNotification,
    status: NotificationStatus,
) -> PushNotification:
    notification.status = status
    await db.flush()
    return notification


def _event_label(event_type: str) -> str:
    labels = {
        "new_release": "新品发售",
        "restock": "补货通知",
        "collab": "联动活动",
        "popup": "快闪活动",
        "other": "情报更新",
    }
    return labels.get(str(getattr(event_type, "value", event_type)), "情报更新")
