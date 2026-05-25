"""
通知推送流程
-----------
编排：查询待推送通知 -> 调用推送对接层 -> 更新通知状态。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import NotificationStatus
from app.push.manager import send_to_token
from app.services import notification_service
from app.utils.logger import logger


async def push_pending_notifications(db: AsyncSession, limit: int = 100) -> int:
    """发送待推送通知并更新状态，返回成功发送的通知数量。"""
    notifications = await notification_service.list_pending_notifications(db, limit)
    if not notifications:
        return 0

    sent_count = 0
    for notification in notifications:
        devices = await notification_service.list_active_devices(db, notification.user_id)
        if not devices:
            await notification_service.update_notification_status(
                db, notification, NotificationStatus.FAILED
            )
            continue

        any_sent = False
        for device in devices:
            if await send_to_token(device.fcm_token, notification.title, notification.body or ""):
                any_sent = True

        status = NotificationStatus.SENT if any_sent else NotificationStatus.FAILED
        await notification_service.update_notification_status(db, notification, status)
        if any_sent:
            sent_count += 1

    logger.info(f"[Push] 处理 {len(notifications)} 条通知，成功 {sent_count}")
    return sent_count
