"""HTTP client used by the Streamlit frontend."""

import os
import time
from datetime import date, datetime
from typing import Any

import httpx
import streamlit as st

DEFAULT_BASE_URL = "http://localhost:8000/api/v1"
FALLBACK_BASE_URLS = ["http://localhost:8080/api/v1"]
DEFAULT_TIMEOUT = 10
CRAWLER_RUN_TIMEOUT = 180
DEFAULT_CACHE_TTL = 5.0


def _configured_base_urls() -> list[str]:
    """Resolve API addresses and keep local dev fallbacks available."""
    try:
        configured = st.secrets.get("API_BASE_URL")
    except Exception:
        configured = None
    configured = configured or os.getenv("GUFRIEND_API_BASE_URL") or DEFAULT_BASE_URL

    urls: list[str] = []
    for url in [configured, DEFAULT_BASE_URL, *FALLBACK_BASE_URLS]:
        clean = str(url).rstrip("/")
        if clean and clean not in urls:
            urls.append(clean)
    return urls


class APIClient:
    """Small synchronous HTTP wrapper for Streamlit pages."""

    def __init__(self):
        self.base_urls = _configured_base_urls()
        self.base_url = self.base_urls[0]

    def login(self, account: str, password: str) -> dict | None:
        r = self._post("/auth/login", {"account": account, "password": password})
        if r and r.status_code == 200:
            data = r.json()
            st.session_state.token = data["access_token"]
            st.session_state.username = data["username"]
            st.session_state.user_id = data["user_id"]
            return data
        return None

    def register(
        self,
        username: str,
        email: str,
        password: str,
        favorite_ip: str | None = None,
        circle: str | None = None,
        initial_keywords: list[str] | None = None,
    ) -> dict | None:
        data = {"username": username, "email": email, "password": password}
        if favorite_ip:
            data["favorite_ip"] = favorite_ip
        if circle:
            data["circle"] = circle
        if initial_keywords:
            data["initial_keywords"] = initial_keywords[:3]
        r = self._post(
            "/auth/register",
            data,
        )
        if r and r.status_code == 200:
            data = r.json()
            st.session_state.token = data["access_token"]
            st.session_state.username = data["username"]
            st.session_state.user_id = data["user_id"]
            return data
        return None

    def get_me(self) -> dict | None:
        r = self._auth_get("/users/me")
        return r.json() if r and r.status_code == 200 else None

    def get_my_permissions(self) -> dict:
        r = self._auth_get("/users/me/permissions")
        return r.json() if r and r.status_code == 200 else {"is_admin": False, "permissions": {}}

    def update_me(self, data: dict) -> bool:
        r = self._auth_patch("/users/me", data)
        return r is not None and r.status_code == 200

    def get_intelligence(
        self,
        status: str = "published",
        page_size: int = 50,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> list:
        path = (
            f"/intelligence/?status={status}&page_size={page_size}"
            f"&sort_by={sort_by}&sort_order={sort_order}"
        )
        r = self._auth_get(path) if st.session_state.get("token") else self._get(path)
        return r.json().get("items", []) if r and r.status_code == 200 else []

    def publish_intelligence(self, item_id: str) -> bool:
        r = self._auth_patch(f"/intelligence/{item_id}", {"status": "published"})
        return r is not None and r.status_code == 200

    def archive_intelligence(self, item_id: str) -> bool:
        r = self._auth_patch(f"/intelligence/{item_id}", {"status": "archived"})
        return r is not None and r.status_code == 200

    def create_intelligence(self, data: dict) -> bool:
        r = self._auth_post("/intelligence/", data)
        return r is not None and r.status_code in {200, 201}

    def import_amiami_html(self, html: str, ip_name: str | None = None) -> dict | None:
        data = {"html": html}
        if ip_name:
            data["ip_name"] = ip_name
        r = self._auth_post("/intelligence/import/amiami-html", data, timeout=30)
        return r.json() if r and r.status_code == 200 else None

    def get_subscriptions(self) -> list:
        r = self._auth_get("/subscriptions/")
        return r.json() if r and r.status_code == 200 else []

    def add_subscription(
        self,
        sub_type: str,
        sub_value: str,
        time_start: Any = None,
        time_end: Any = None,
    ) -> bool:
        data = {"sub_type": sub_type, "sub_value": sub_value}
        if time_start:
            data["time_start"] = self._serialize_datetime(time_start)
        if time_end:
            data["time_end"] = self._serialize_datetime(time_end, end_of_day=True)
        r = self._auth_post("/subscriptions/", data)
        return r is not None and r.status_code == 200

    def toggle_subscription(self, sub_id: str, is_active: bool) -> bool:
        r = self._auth_patch(f"/subscriptions/{sub_id}", {"is_active": is_active})
        return r is not None and r.status_code == 200

    def delete_subscription(self, sub_id: str) -> bool:
        r = self._auth_delete(f"/subscriptions/{sub_id}")
        return r is not None and r.status_code == 200

    def get_notifications(self, limit: int = 50) -> list:
        r = self._auth_get(f"/notifications/?limit={limit}&intelligence_only=true")
        return r.json() if r and r.status_code == 200 else []

    def mark_read(self, notif_id: str) -> bool:
        r = self._auth_patch(f"/notifications/{notif_id}/read")
        return r is not None and r.status_code == 200

    def get_admins(self) -> list:
        r = self._auth_get("/admin/admins")
        return r.json() if r and r.status_code == 200 else []

    def create_admin(self, data: dict) -> tuple[bool, str]:
        r = self._auth_post("/admin/admins", data)
        if r and r.status_code == 200:
            return True, "管理员创建成功"
        return False, self._error_message(r, "创建管理员失败")

    def delete_admin(self, admin_id: str) -> bool:
        r = self._auth_delete(f"/admin/admins/{admin_id}")
        return r is not None and r.status_code == 200

    def get_regular_users(self) -> list:
        r = self._auth_get("/admin/users")
        return r.json() if r and r.status_code == 200 else []

    def get_crawlers(self) -> list:
        r = self._auth_get("/crawlers/")
        return r.json() if r and r.status_code == 200 else []

    def update_crawler(self, name: str, data: dict) -> bool:
        r = self._auth_patch(f"/crawlers/{name}", data)
        return r is not None and r.status_code == 200

    def run_crawler(self, name: str) -> dict | None:
        r = self._auth_post(f"/crawlers/{name}/run", {}, timeout=CRAWLER_RUN_TIMEOUT)
        return r.json() if r and r.status_code == 200 else None

    def run_crawler_background(self, name: str) -> dict | None:
        r = self._auth_post(f"/crawlers/{name}/run-background", {})
        return r.json() if r and r.status_code == 200 else None

    def stop_crawler(self, name: str) -> dict | None:
        r = self._auth_post(f"/crawlers/{name}/stop", {})
        return r.json() if r and r.status_code == 200 else None

    def get_crawl_logs(self, limit: int = 20) -> list:
        r = self._auth_get(f"/crawlers/logs/recent?limit={limit}")
        return r.json() if r and r.status_code == 200 else []

    def clear_crawl_logs(self, source: str | None = None) -> bool:
        path = "/crawlers/logs"
        if source:
            path += f"?source={source}"
        r = self._auth_delete(path)
        return r is not None and r.status_code == 200

    def get_crawler_keywords(self, crawler_name: str | None = None) -> list:
        path = "/crawlers/keywords"
        if crawler_name:
            path += f"?crawler_name={crawler_name}"
        r = self._auth_get(path)
        return r.json() if r and r.status_code == 200 else []

    def add_crawler_keyword(self, crawler_name: str, keyword: str) -> bool:
        r = self._auth_post(
            "/crawlers/keywords",
            {"crawler_name": crawler_name, "keyword": keyword},
        )
        return r is not None and r.status_code == 200

    def delete_crawler_keyword(self, keyword_id: str) -> bool:
        r = self._auth_delete(f"/crawlers/keywords/{keyword_id}")
        return r is not None and r.status_code == 200

    def get_community_circles(self) -> list:
        r = self._get("/community/circles")
        return r.json() if r and r.status_code == 200 else []

    def create_community_post(
        self,
        circle_id: str,
        post_type: str,
        title: str,
        content: str = "",
        media_urls: list[str] | None = None,
    ) -> bool:
        data = {
            "circle_id": circle_id,
            "post_type": post_type,
            "title": title,
            "content": content or None,
            "media_urls": media_urls or [],
        }
        r = self._auth_post("/community/posts", data)
        return r is not None and r.status_code in {200, 201}

    def get_circle_feed(
        self,
        circle_id: str,
        post_type: str | None = None,
        page_size: int = 50,
    ) -> dict:
        path = f"/community/circles/{circle_id}/posts?page=1&page_size={page_size}"
        if post_type:
            path += f"&post_type={post_type}"
        r = self._get(path)
        return r.json() if r and r.status_code == 200 else {"items": [], "total": 0}

    def create_community_circle(self, name: str, icon_url: str | None = None) -> bool:
        data = {"name": name}
        if icon_url:
            data["icon_url"] = icon_url
        r = self._auth_post("/community/circles", data)
        return r is not None and r.status_code in {200, 201}

    def get_community_posts(
        self,
        status: str | None = None,
        circle_id: str | None = None,
        page_size: int = 50,
    ) -> dict:
        params = [f"page_size={page_size}"]
        if status:
            params.append(f"status={status}")
        if circle_id:
            params.append(f"circle_id={circle_id}")
        path = f"/community/posts?{'&'.join(params)}"
        r = self._auth_get(path)
        return r.json() if r and r.status_code == 200 else {"items": [], "total": 0}

    def ban_community_post(self, post_id: str) -> bool:
        r = self._auth_patch(f"/community/posts/{post_id}/ban")
        return r is not None and r.status_code == 200

    def _auth_headers(self) -> dict:
        token = st.session_state.get("token", "")
        return {"Authorization": f"Bearer {token}"} if token else {}

    def _get(self, path: str, cache_ttl: float | None = DEFAULT_CACHE_TTL):
        return self._request("GET", path, cache_ttl=cache_ttl)

    def _post(self, path: str, data: dict, timeout: float = DEFAULT_TIMEOUT):
        return self._request("POST", path, json=data, timeout=timeout)

    def _auth_get(self, path: str, cache_ttl: float | None = DEFAULT_CACHE_TTL):
        return self._request("GET", path, auth=True, cache_ttl=cache_ttl)

    def _auth_post(self, path: str, data: dict, timeout: float = DEFAULT_TIMEOUT):
        return self._request("POST", path, auth=True, json=data, timeout=timeout)

    def _auth_patch(self, path: str, data: dict | None = None):
        return self._request("PATCH", path, auth=True, json=data or {})

    def _auth_delete(self, path: str):
        return self._request("DELETE", path, auth=True)

    def _request(
        self,
        method: str,
        path: str,
        auth: bool = False,
        json: dict | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        cache_ttl: float | None = None,
    ):
        st.session_state.api_error = ""
        headers = self._auth_headers() if auth else {}
        last_error = ""
        cache_key = None
        if method == "GET" and cache_ttl:
            cache_key = (method, path, st.session_state.get("token", "") if auth else "")
            cache = st.session_state.setdefault("api_cache", {})
            cached = cache.get(cache_key)
            if cached and time.monotonic() - cached["time"] <= cache_ttl:
                return cached["response"]

        for base_url in self.base_urls:
            try:
                response = httpx.request(
                    method,
                    f"{base_url}{path}",
                    headers=headers,
                    json=json,
                    timeout=timeout,
                )
                if response.status_code in {502, 503, 504} and base_url != self.base_urls[-1]:
                    last_error = f"{base_url} 返回 HTTP {response.status_code}"
                    continue

                self.base_url = base_url
                if response.status_code >= 400:
                    st.session_state.api_error = self._error_message(
                        response,
                        f"请求失败：HTTP {response.status_code}",
                    )
                if response.status_code < 400 and cache_key:
                    st.session_state.api_cache[cache_key] = {
                        "time": time.monotonic(),
                        "response": response,
                    }
                elif response.status_code < 400 and method != "GET":
                    st.session_state.pop("api_cache", None)
                return response
            except httpx.TimeoutException:
                last_error = f"{base_url} 请求超时，已等待 {timeout:.0f} 秒"
            except httpx.RequestError as e:
                last_error = f"{base_url} 无法连接后端：{e}"

            if base_url == self.base_urls[-1]:
                break

        st.session_state.api_error = (
            f"{last_error}。请确认 FastAPI 后端已启动。当前尝试地址："
            f"{'、'.join(self.base_urls)}"
        )
        return None

    @staticmethod
    def _error_message(response, fallback: str) -> str:
        if response is None:
            return fallback
        try:
            return response.json().get("detail", fallback)
        except Exception:
            return fallback

    @staticmethod
    def _serialize_datetime(value, end_of_day: bool = False) -> str:
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, date):
            suffix = "T23:59:59" if end_of_day else "T00:00:00"
            return f"{value.isoformat()}{suffix}"
        if hasattr(value, "isoformat"):
            text = value.isoformat()
            if "T" in text:
                return text
            suffix = "T23:59:59" if end_of_day else "T00:00:00"
            return f"{text}{suffix}"
        return str(value)


api = APIClient()
