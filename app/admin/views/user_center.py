"""
用户中心 — 前后端分离版
========================
不再直接操作数据库，所有数据读写通过 api_client 调用后端 API。
"""

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st
from sqlalchemy import select

from app.admin.api_client import api
from app.core.database import async_session_factory
from app.core.security import hash_password, verify_password
from app.models.admin import Admin
from app.models.subscription import Subscription, SubscriptionType
from app.models.user import User


def show():
    st.title("谷友用户中心")
    st.caption("谷圈情报订阅与帮抢平台")

    # 初始化 session
    if "token" not in st.session_state:
        st.session_state.token = ""
    if "user_id" not in st.session_state:
        st.session_state.user_id = ""
    if "username" not in st.session_state:
        st.session_state.username = ""
    if "help_intel_id" not in st.session_state:
        st.session_state.help_intel_id = ""
    if "help_product" not in st.session_state:
        st.session_state.help_product = ""
    if "sub_form_key" not in st.session_state:
        st.session_state.sub_form_key = 0

    # ---- 未登录：登录/注册 ----
    if not st.session_state.get("user_id"):
        tab1, tab2 = st.tabs(["登录", "注册"])

        with tab1:
            with st.form("登录表单"):
                account = st.text_input("用户名或邮箱", key="login_account")
                password = st.text_input("密码", type="password", key="login_pwd")
                submitted = st.form_submit_button("登录", type="primary", use_container_width=True)
                if submitted:
                    if account and password:
                        result = api.login(account, password)
                        if result:
                            st.session_state.user_id = result["user_id"]
                            st.session_state.username = result["username"]
                            # 检查管理员
                            st.session_state.is_admin = asyncio.run(_check_admin_local(result["user_id"]))
                            if st.session_state.is_admin:
                                st.session_state.admin_perms = asyncio.run(_get_admin_perms_local(result["user_id"]))
                            st.success(f"欢迎回来，{result['username']}！")
                            st.rerun()
                        else:
                            st.error("用户名或密码错误")
                    else:
                        st.warning("请填写用户名和密码")

        with tab2:
            with st.form("注册表单"):
                new_user = st.text_input("用户名", key="reg_user")
                new_email = st.text_input("邮箱", key="reg_email")
                new_pwd = st.text_input("密码", type="password", key="reg_pwd")
                submitted2 = st.form_submit_button("注册", type="primary", use_container_width=True)
                if submitted2:
                    if new_user and new_email and new_pwd:
                        result = api.register(new_user, new_email, new_pwd)
                        if result:
                            st.session_state.user_id = result["user_id"]
                            st.session_state.username = result["username"]
                            st.success("注册成功！切换到登录页面登录")
                        else:
                            st.error("注册失败，用户名或邮箱可能已存在")
                    else:
                        st.warning("请填写所有字段")
        return

    # ---- 已登录 ----
    is_admin_user = st.session_state.get("is_admin", False)

    # 侧边栏用户信息
    st.sidebar.success(f"已登录：{st.session_state.username}")
    user_data = api.get_me()
    if user_data:
        st.sidebar.caption(f"邮箱：{user_data.get('email', '')}")
        st.sidebar.caption(f"注册时间：{user_data.get('created_at', '')[:10]}")

    # 修改密码
    with st.sidebar.expander("修改密码"):
        old_pwd = st.text_input("旧密码", type="password", key="sidebar_old_pwd")
        new_pwd = st.text_input("新密码", type="password", key="sidebar_new_pwd")
        if st.button("确认修改", key="sidebar_chpwd"):
            if old_pwd and new_pwd:
                if api.update_me({"password": new_pwd}):
                    st.success("密码修改成功")
                else:
                    st.error("修改失败")
            else:
                st.warning("请填写新旧密码")

    if st.sidebar.button("退出登录"):
        for key in ["token", "user_id", "username", "help_intel_id",
                     "help_product", "is_admin", "admin_perms"]:
            st.session_state.pop(key, None)
        st.rerun()

    # ---- 帮抢弹窗 ----
    if st.session_state.get("help_intel_id"):
        with st.form("帮抢登记"):
            st.subheader("帮我抢")
            st.caption(f"商品：{st.session_state.help_product}")
            qty = st.number_input("数量", min_value=1, max_value=99, value=1)
            contact = st.text_input("联系方式", placeholder="QQ号 / 微信号 / 手机号")
            note = st.text_area("备注（选填）")
            c1, c2 = st.columns(2)
            with c1:
                if st.form_submit_button("提交帮抢", type="primary", use_container_width=True):
                    if contact.strip():
                        ok = api.submit_purchase(
                            st.session_state.help_product, qty, contact.strip(), note
                        )
                        if ok:
                            st.success("帮抢请求已提交！")
                            st.session_state.help_intel_id = ""
                            st.session_state.help_product = ""
                            st.rerun()
                        else:
                            st.error("提交失败")
                    else:
                        st.warning("请填写联系方式")
            with c2:
                if st.form_submit_button("取消"):
                    st.session_state.help_intel_id = ""
                    st.session_state.help_product = ""
                    st.rerun()

    # ---- 标签 ----
    if is_admin_user:
        tab_names = ["📋 情报浏览", "🔔 我的订阅", "📬 我的通知", "🙏 我的帮抢"]
    else:
        tab_names = ["💬 社区", "🔔 我的订阅", "📬 我的通知", "🙏 我的帮抢"]

    tab1, tab2, tab3, tab4 = st.tabs(tab_names)

    # ---- Tab1: 情报/社区 ----
    with tab1:
        if is_admin_user:
            status_filter = st.radio("查看", ["已发布", "草稿"], horizontal=True)
            sts = "published" if status_filter == "已发布" else "draft"
            items = api.get_intelligence(sts)
            if not items:
                st.info("暂无情报")
            else:
                st.caption(f"共 {len(items)} 条")
                for item in items:
                    _show_intelligence_card(item, sts, is_admin_user)
        else:
            st.info("社区功能即将上线，敬请期待")

    # ---- Tab2: 订阅 ----
    with tab2:
        subs = api.get_subscriptions()
        st.caption(f"共 {len(subs)} 个订阅")

        col_type, col_val, col_st, col_ed, col_btn = st.columns([0.8, 1.2, 0.7, 0.7, 0.6])
        with col_type:
            sub_type = st.selectbox("类型",
                options=[t.value for t in SubscriptionType],
                format_func=lambda x: {"ip":"IP订阅","character":"角色订阅","shop":"店铺订阅","keyword":"关键词订阅"}.get(x, x),
                key=f"new_sub_type_{st.session_state.sub_form_key}")
        with col_val:
            sub_value = st.text_input("订阅内容",
                key=f"new_sub_val_{st.session_state.sub_form_key}",
                placeholder="如 原神 / Azur Lane")
        with col_st:
            time_start = st.date_input("起始（可选）", value=None,
                key=f"new_time_start_{st.session_state.sub_form_key}", format="YYYY-MM-DD")
        with col_ed:
            time_end = st.date_input("终止（可选）", value=None,
                key=f"new_time_end_{st.session_state.sub_form_key}", format="YYYY-MM-DD")
        with col_btn:
            st.caption("")
            if st.button("添加", key=f"add_sub_{st.session_state.sub_form_key}", type="primary"):
                if sub_value.strip():
                    ok = api.add_subscription(sub_type, sub_value.strip())
                    if ok:
                        st.success(f"已添加：{sub_type}:{sub_value}")
                        st.session_state.sub_form_key += 1
                        st.rerun()
                    else:
                        st.error("添加失败，可能已存在相同订阅")
                else:
                    st.warning("请输入订阅内容")

        st.divider()
        if not subs:
            st.info("还没有订阅，添加一个吧")
        else:
            for sub in subs:
                c1, c2, c3 = st.columns([3, 1, 1])
                with c1:
                    type_map = {"ip":"IP","character":"角色","shop":"店铺","keyword":"关键词"}
                    icon = "🟢" if sub.get("is_active") else "⚫"
                    st.write(f"{icon} **{type_map.get(sub['sub_type'], sub['sub_type'])}**: {sub['sub_value']}")
                with c2:
                    btn = "禁用" if sub.get("is_active") else "启用"
                    if st.button(btn, key=f"tog_{sub['id']}"):
                        api.toggle_subscription(sub["id"], not sub.get("is_active"))
                        st.rerun()
                with c3:
                    if st.button("删除", key=f"del_{sub['id']}"):
                        api.delete_subscription(sub["id"])
                        st.rerun()

    # ---- Tab3: 通知 ----
    with tab3:
        notifs = api.get_notifications()
        st.caption(f"共 {len(notifs)} 条通知")
        if not notifs:
            st.info("暂无通知。当您订阅的IP/角色有新情报发布时会显示。")
        else:
            for n in notifs:
                _show_notification_card(n)

    # ---- Tab4: 帮抢 ----
    with tab4:
        purchases = api.get_purchases()
        st.caption(f"共 {len(purchases)} 条帮抢记录")
        if not purchases:
            st.info("还没有帮抢记录")
        else:
            for p in purchases:
                status_icon = {"pending":"🟡","accepted":"🔵","processing":"🟠","completed":"🟢","failed":"🔴","cancelled":"⚫"}.get(p.get("status"), "❓")
                status_label = {"pending":"待处理","accepted":"已接单","processing":"处理中","completed":"已完成","failed":"失败","cancelled":"已取消"}.get(p.get("status"), p.get("status"))
                st.markdown(f"{status_icon} **{p.get('product_name', '')}**")
                parts = [f"状态: {status_label}", f"数量: {p.get('quantity', '')}"]
                if p.get("contact_info"): parts.append(f"联系: {p['contact_info']}")
                st.caption(" | ".join(parts))
                if p.get("status") == "pending":
                    if st.button("取消", key=f"cancel_{p['id']}"):
                        api.cancel_purchase(p["id"])
                        st.success("已取消")
                        st.rerun()
                st.divider()


# ================= 界面卡片 =================

def _show_intelligence_card(item, status, is_admin_user):
    """情报卡片"""
    st.markdown(f"{'🟢' if status=='published' else '🟡'} **{item.get('title', '')}**")
    parts = []
    if item.get("ip_name"): parts.append(f"IP: {item['ip_name']}")
    if item.get("character_name"): parts.append(f"角色: {item['character_name']}")
    if item.get("event_type"):
        parts.append({"new_release":"新品","restock":"补货","collab":"联动","popup":"快闪"}.get(item['event_type'], item['event_type']))
    if item.get("ai_confidence"): parts.append(f"置信度: {item['ai_confidence']:.0%}")
    st.caption(" | ".join(parts))
    # 帮抢按钮 — 仅已发布情报
    if status == "published":
        if st.button("帮我抢", key=f"help_{item.get('id')}", type="primary"):
            st.session_state.help_intel_id = item.get("id", "")
            st.session_state.help_product = item.get("title", "")
            st.rerun()
    st.divider()


def _show_notification_card(n):
    """通知卡片"""
    icon = {"pending":"🟡","sent":"🟢","read":"☑️","failed":"❌"}.get(n.get("status"), "🟡")
    st.markdown(f"{icon} **{n.get('title', '')}**")
    if n.get("body"): st.caption(n["body"])
    st.divider()


# ================= 本地管理员检查（唯一残留的本地查询） =================

async def _check_admin_local(user_id: str) -> bool:
    import uuid
    async with async_session_factory() as db:
        result = await db.execute(select(Admin))
        uid = uuid.UUID(user_id)
        for a in result.scalars().all():
            try:
                if uuid.UUID(str(a.user_id)) == uid:
                    return True
            except Exception:
                continue
        return False


async def _get_admin_perms_local(user_id: str) -> dict:
    import uuid
    async with async_session_factory() as db:
        result = await db.execute(select(Admin))
        uid = uuid.UUID(user_id)
        for a in result.scalars().all():
            try:
                if uuid.UUID(str(a.user_id)) == uid:
                    return a.all_permissions
            except Exception:
                continue
        return {}
