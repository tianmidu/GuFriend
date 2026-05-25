"""
FCM 推送适配器
--------------
Firebase Cloud Messaging 推送实现。

当前为接口框架 — FCM 需要 Firebase 项目凭证。
配置好 FCM_CREDENTIALS_PATH 后即可启用真实推送。
"""

from app.utils.logger import logger


class FCMPushAdapter:
    """
    FCM 推送适配器

    用法（配置后）：
        adapter = FCMPushAdapter(credentials_path="./firebase.json")
        await adapter.send(token, "标题", "内容")

    暂未配置时，推送内容仅记录到数据库和日志。
    """

    def __init__(self, credentials_path: str = ""):
        self.credentials_path = credentials_path
        self._initialized = False

        if credentials_path:
            self._init_firebase()

    def _init_firebase(self) -> None:
        """初始化 Firebase SDK"""
        try:
            import firebase_admin
            from firebase_admin import credentials, messaging

            if not firebase_admin._apps:
                cred = credentials.Certificate(self.credentials_path)
                firebase_admin.initialize_app(cred)

            self._messaging = messaging
            self._initialized = True
            logger.info("[FCM] Firebase 初始化成功")
        except ImportError:
            logger.warning("[FCM] firebase-admin 未安装，推送仅记录到数据库")
        except FileNotFoundError:
            logger.warning(f"[FCM] 凭证文件不存在: {self.credentials_path}")
        except Exception as e:
            logger.warning(f"[FCM] 初始化失败: {e}")

    @property
    def available(self) -> bool:
        """FCM 是否可用"""
        return self._initialized

    async def send(self, token: str, title: str, body: str) -> bool:
        """
        向单个设备发送推送

        返回：是否发送成功
        """
        if not self._initialized:
            logger.info(f"[FCM] (模拟) 推送 → {title}")
            return False

        try:
            from firebase_admin import messaging

            message = messaging.Message(
                notification=messaging.Notification(title=title, body=body),
                token=token,
            )
            messaging.send(message)
            return True
        except Exception as e:
            logger.error(f"[FCM] 发送失败: {e}")
            return False


# 全局实例 — 从配置创建
from app.core.config import settings

fcm_adapter = FCMPushAdapter(settings.FCM_CREDENTIALS_PATH)
