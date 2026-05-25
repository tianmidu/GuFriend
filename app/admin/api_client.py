"""
API 客户端 — 前后端分离的桥梁
==============================
Streamlit 界面不再直接操作数据库。
所有数据读写通过 HTTP 调用后端 FastAPI。

用法：
    from app.admin.api_client import api

    # 登录
    data = api.login("admin", "admin123456")

    # 带认证的请求
    subscriptions = api.get_subscriptions()
"""

import os

import httpx
import streamlit as st

DEFAULT_BASE_URL = "http://localhost:8080/api/v1"


def _resolve_base_url() -> str:
    """Resolve backend API address from Streamlit secrets or env."""
    try:
        return st.secrets.get("API_BASE_URL") or os.getenv("GUFRIEND_API_BASE_URL", DEFAULT_BASE_URL)
    except Exception:
        return os.getenv("GUFRIEND_API_BASE_URL", DEFAULT_BASE_URL)


class APIClient:
    """HTTP API 客户端，自动管理 Token 和请求头"""

    def __init__(self):
        self.base_url = _resolve_base_url().rstrip("/")

    # ============================================
    # 认证相关
    # ============================================

    def login(self, account: str, password: str) -> dict | None:
        """登录 — 成功返回用户数据并保存 Token 到 session"""
        r = self._post("/auth/login", {
            "account": account, "password": password
        })
        if r and r.status_code == 200:
            data = r.json()
            st.session_state.token = data["access_token"]
            st.session_state.username = data["username"]
            st.session_state.user_id = data["user_id"]
            return data
        return None

    def register(self, username: str, email: str, password: str) -> dict | None:
        """注册新用户"""
        r = self._post("/auth/register", {
            "username": username, "email": email, "password": password
        })
        if r and r.status_code == 200:
            data = r.json()
            st.session_state.token = data["access_token"]
            st.session_state.username = data["username"]
            st.session_state.user_id = data["user_id"]
            return data
        return None

    # ============================================
    # 用户相关
    # ============================================

    def get_me(self) -> dict | None:
        """获取当前登录用户的个人信息"""
        r = self._auth_get("/users/me")
        return r.json() if r and r.status_code == 200 else None

    def get_my_permissions(self) -> dict:
        """获取当前用户的管理员权限信息"""
        r = self._auth_get("/users/me/permissions")
        if r and r.status_code == 200:
            return r.json()
        return {"is_admin": False, "permissions": {}}

    def update_me(self, data: dict) -> bool:
        """修改当前用户的个人信息"""
        r = self._auth_patch("/users/me", data)
        return r is not None and r.status_code == 200

    # ============================================
    # 情报相关
    # ============================================

    def get_intelligence(self, status: str = "published", page_size: int = 50) -> list:
        """获取情报列表（分页）"""
        path = f"/intelligence/?status={status}&page_size={page_size}"
        r = self._auth_get(path) if st.session_state.get("token") else self._get(path)
        if r and r.status_code == 200:
            return r.json().get("items", [])
        return []

    def publish_intelligence(self, item_id: str) -> bool:
        """发布情报（草稿→已发布）"""
        r = self._auth_patch(f"/intelligence/{item_id}", {"status": "published"})
        return r is not None and r.status_code == 200

    def archive_intelligence(self, item_id: str) -> bool:
        """归档情报"""
        r = self._auth_patch(f"/intelligence/{item_id}", {"status": "archived"})
        return r is not None and r.status_code == 200

    # ============================================
    # 订阅相关
    # ============================================

    def get_subscriptions(self) -> list:
        """获取当前用户的所有订阅"""
        r = self._auth_get("/subscriptions/")
        return r.json() if r and r.status_code == 200 else []

    def add_subscription(self, sub_type: str, sub_value: str,
                         time_start: str | None = None,
                         time_end: str | None = None) -> bool:
        """新增一条订阅"""
        data = {
            "sub_type": sub_type, "sub_value": sub_value,
        }
        if time_start:
            data["time_start"] = self._serialize_datetime(time_start)
        if time_end:
            data["time_end"] = self._serialize_datetime(time_end, end_of_day=True)
        r = self._auth_post("/subscriptions/", data)
        return r is not None and r.status_code == 200

    def toggle_subscription(self, sub_id: str, is_active: bool) -> bool:
        """启用或禁用订阅"""
        r = self._auth_patch(f"/subscriptions/{sub_id}", {"is_active": is_active})
        return r is not None and r.status_code == 200

    def delete_subscription(self, sub_id: str) -> bool:
        """删除订阅"""
        r = self._auth_delete(f"/subscriptions/{sub_id}")
        return r is not None and r.status_code == 200

    # ============================================
    # 通知相关
    # ============================================

    def get_notifications(self, limit: int = 50) -> list:
        """获取当前用户的通知列表"""
        r = self._auth_get(f"/notifications/?limit={limit}")
        return r.json() if r and r.status_code == 200 else []

    def mark_read(self, notif_id: str) -> bool:
        """标记通知为已读"""
        r = self._auth_patch(f"/notifications/{notif_id}/read")
        return r is not None and r.status_code == 200

    # ============================================
    # 帮抢相关
    # ============================================

    def get_purchases(self) -> list:
        """获取当前用户的帮抢记录"""
        r = self._auth_get("/purchase/")
        return r.json() if r and r.status_code == 200 else []

    def submit_purchase(self, product_name: str, quantity: int,
                        contact_info: str, notes: str = "") -> bool:
        """提交帮抢请求"""
        r = self._auth_post("/purchase/", {
            "product_name": product_name,
            "quantity": quantity,
            "contact_info": contact_info,
            "notes": notes or "",
        })
        return r is not None and r.status_code == 200

    def cancel_purchase(self, purchase_id: str) -> bool:
        """取消帮抢请求（仅 pending 状态可取消）"""
        r = self._auth_patch(f"/purchase/{purchase_id}", {"status": "cancelled"})
        return r is not None and r.status_code == 200

    def update_purchase_status(
        self,
        purchase_id: str,
        status: str,
        admin_notes: str | None = None,
    ) -> bool:
        """管理员更新帮抢状态。"""
        data = {"status": status}
        if admin_notes:
            data["admin_notes"] = admin_notes
        r = self._auth_patch(f"/purchase/{purchase_id}", data)
        return r is not None and r.status_code == 200

    # ============================================
    # 管理员相关
    # ============================================

    def get_admins(self) -> list:
        """获取管理员列表"""
        r = self._auth_get("/admin/admins")
        return r.json() if r and r.status_code == 200 else []

    def create_admin(self, data: dict) -> tuple[bool, str]:
        """创建管理员"""
        r = self._auth_post("/admin/admins", data)
        if r and r.status_code == 200:
            return True, "管理员创建成功"
        return False, self._error_message(r, "创建管理员失败")

    def delete_admin(self, admin_id: str) -> bool:
        """删除管理员"""
        r = self._auth_delete(f"/admin/admins/{admin_id}")
        return r is not None and r.status_code == 200

    def get_regular_users(self) -> list:
        """获取普通用户列表"""
        r = self._auth_get("/admin/users")
        return r.json() if r and r.status_code == 200 else []

    # ============================================
    # 爬虫管理相关
    # ============================================

    def get_crawlers(self) -> list:
        """获取爬虫配置"""
        r = self._auth_get("/crawlers/")
        return r.json() if r and r.status_code == 200 else []

    def update_crawler(self, name: str, data: dict) -> bool:
        """更新爬虫配置"""
        r = self._auth_patch(f"/crawlers/{name}", data)
        return r is not None and r.status_code == 200

    def run_crawler(self, name: str) -> dict | None:
        """立即运行爬虫"""
        r = self._auth_post(f"/crawlers/{name}/run", {})
        return r.json() if r and r.status_code == 200 else None

    def get_crawl_logs(self, limit: int = 20) -> list:
        """获取最近采集日志"""
        r = self._auth_get(f"/crawlers/logs/recent?limit={limit}")
        return r.json() if r and r.status_code == 200 else []

    # ============================================
    # HTTP 请求底层方法
    # ============================================

    def _auth_headers(self) -> dict:
        """构造带 Token 的请求头"""
        token = st.session_state.get("token", "")
        return {"Authorization": f"Bearer {token}"} if token else {}

    def _get(self, path: str):
        """无需认证的 GET 请求"""
        return self._request("GET", path)

    def _post(self, path: str, data: dict):
        """无需认证的 POST 请求"""
        return self._request("POST", path, json=data)

    def _auth_get(self, path: str):
        """需认证的 GET 请求"""
        return self._request("GET", path, auth=True)

    def _auth_post(self, path: str, data: dict):
        """需认证的 POST 请求"""
        return self._request("POST", path, auth=True, json=data)

    def _auth_patch(self, path: str, data: dict | None = None):
        """需认证的 PATCH 请求"""
        return self._request("PATCH", path, auth=True, json=data or {})

    def _auth_delete(self, path: str):
        """需认证的 DELETE 请求"""
        return self._request("DELETE", path, auth=True)

    def _request(self, method: str, path: str, auth: bool = False, json: dict | None = None):
        """统一 HTTP 请求入口，记录最后一次错误便于页面展示。"""
        st.session_state.api_error = ""
        headers = self._auth_headers() if auth else {}
        try:
            response = httpx.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                json=json,
                timeout=10,
            )
            if response.status_code >= 400:
                st.session_state.api_error = self._error_message(
                    response, f"请求失败：HTTP {response.status_code}"
                )
            return response
        except httpx.RequestError as e:
            st.session_state.api_error = f"无法连接后端：{e}"
            return None

    @staticmethod
    def _error_message(response, fallback: str) -> str:
        """从 API 错误响应里提取提示文本。"""
        if response is None:
            return fallback
        try:
            return response.json().get("detail", fallback)
        except Exception:
            return fallback

    @staticmethod
    def _serialize_datetime(value, end_of_day: bool = False) -> str:
        """Serialize Streamlit date/datetime values for the API."""
        if hasattr(value, "isoformat"):
            text = value.isoformat()
            if "T" in text:
                return text
            suffix = "T23:59:59" if end_of_day else "T00:00:00"
            return f"{text}{suffix}"
        return str(value)


# 全局单例 — 所有页面通过这个实例访问后端
api = APIClient()
