"""
Push 对接层
-----------
只封装具体推送通道，不处理数据库和业务状态。
"""

from app.push.fcm import fcm_adapter


async def send_to_token(token: str, title: str, body: str) -> bool:
    """向单个设备 token 发送推送。"""
    return await fcm_adapter.send(token, title, body)
