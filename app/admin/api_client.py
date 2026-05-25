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

import streamlit as st
import httpx

BASE_URL = "http://localhost:8080/api/v1"


class APIClient:
    """HTTP API 客户端，自动管理 Token 和请求头"""

    def __init__(self):
        self.base_url = BASE_URL

    # ============================================
    # 认证相关
    # ============================================

    def login(self, account: str, password: str) -> dict | None:
        """登录 — 成功返回用户数据并保存 Token 到 session"""
        try:
            r = httpx.post(f"{self.base_url}/auth/login", json={
                "account": account, "password": password
            }, timeout=10)
            if r.status_code == 200:
                data = r.json()
                # 把登录状态存到 Streamlit 会话里
                st.session_state.token = data["access_token"]
                st.session_state.username = data["username"]
                st.session_state.user_id = data["user_id"]
                return data
        except Exception:
            pass
        return None

    def register(self, username: str, email: str, password: str) -> dict | None:
        """注册新用户"""
        try:
            r = httpx.post(f"{self.base_url}/auth/register", json={
                "username": username, "email": email, "password": password
            }, timeout=10)
            if r.status_code == 200:
                data = r.json()
                st.session_state.token = data["access_token"]
                st.session_state.username = data["username"]
                st.session_state.user_id = data["user_id"]
                return data
        except Exception:
            pass
        return None

    # ============================================
    # 用户相关
    # ============================================

    def get_me(self) -> dict | None:
        """获取当前登录用户的个人信息"""
        r = self._auth_get("/users/me")
        return r.json() if r and r.status_code == 200 else None

    def update_me(self, data: dict) -> bool:
        """修改当前用户的个人信息"""
        r = self._auth_patch("/users/me", data)
        return r is not None and r.status_code == 200

    # ============================================
    # 情报相关
    # ============================================

    def get_intelligence(self, status: str = "published", page_size: int = 50) -> list:
        """获取情报列表（分页）"""
        r = self._get(f"/intelligence/?status={status}&page_size={page_size}")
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
        r = self._auth_post("/subscriptions/", {
            "sub_type": sub_type, "sub_value": sub_value,
        })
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

    # ============================================
    # HTTP 请求底层方法
    # ============================================

    def _auth_headers(self) -> dict:
        """构造带 Token 的请求头"""
        token = st.session_state.get("token", "")
        return {"Authorization": f"Bearer {token}"} if token else {}

    def _get(self, path: str):
        """无需认证的 GET 请求"""
        try:
            return httpx.get(f"{self.base_url}{path}", timeout=10)
        except Exception:
            return None

    def _auth_get(self, path: str):
        """需认证的 GET 请求"""
        try:
            return httpx.get(f"{self.base_url}{path}",
                           headers=self._auth_headers(), timeout=10)
        except Exception:
            return None

    def _auth_post(self, path: str, data: dict):
        """需认证的 POST 请求"""
        try:
            return httpx.post(f"{self.base_url}{path}",
                            headers=self._auth_headers(), json=data, timeout=10)
        except Exception:
            return None

    def _auth_patch(self, path: str, data: dict | None = None):
        """需认证的 PATCH 请求"""
        try:
            return httpx.patch(f"{self.base_url}{path}",
                             headers=self._auth_headers(),
                             json=data or {}, timeout=10)
        except Exception:
            return None

    def _auth_delete(self, path: str):
        """需认证的 DELETE 请求"""
        try:
            return httpx.delete(f"{self.base_url}{path}",
                              headers=self._auth_headers(), timeout=10)
        except Exception:
            return None


# 全局单例 — 所有页面通过这个实例访问后端
api = APIClient()
