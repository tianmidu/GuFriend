"""
Push 管理器
-----------
负责批量推送的调度、限频和状态更新。
"""

from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import NotificationStatus, PushNotification
from app.push.fcm import fcm_adapter
from app.utils.logger import logger


async def push_pending_notifications(db: AsyncSession) -> int:
    """
    推送所有待发送的通知

    工作流：
    1. 查询 status=pending 的通知
    2. 获取每个通知对应的用户设备 Token
    3. 通过 FCM 发送
    4. 更新通知状态（sent / failed）

    返回：成功发送的数量
    """
    # 查询待发送通知
    result = await db.execute(
        select(PushNotification)
        .where(PushNotification.status == NotificationStatus.PENDING)
        .limit(100)
    )
    notifications = result.scalars().all()

    if not notifications:
        return 0

    sent_count = 0

    for notification in notifications:
        # 获取用户的活跃设备 Token
        from app.models.notification import UserDevice

        device_result = await db.execute(
            select(UserDevice)
            .where(
                UserDevice.user_id == notification.user_id,
                UserDevice.is_active == True,
            )
        )
        devices = device_result.scalars().all()

        if not devices:
            # 无设备，标记为失败
            notification.status = NotificationStatus.FAILED
            continue

        # 向所有设备推送
        any_sent = False
        for device in devices:
            success = await fcm_adapter.send(
                device.fcm_token, notification.title, notification.body or ""
            )
            if success:
                any_sent = True

        notification.status = NotificationStatus.SENT if any_sent else NotificationStatus.FAILED
        if any_sent:
            sent_count += 1

    await db.flush()
    logger.info(f"[Push] 处理 {len(notifications)} 条通知，成功 {sent_count}")
    return sent_count
