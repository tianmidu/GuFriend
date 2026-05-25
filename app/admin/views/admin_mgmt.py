"""
管理员管理页面
-------------
仅通过后端 API 创建、查看、删除管理员。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st

from app.admin.api_client import api


def show():
    st.title("管理员管理")
    st.caption("创建管理员账号并分配权限")

    tab1, tab2 = st.tabs(["管理员列表", "创建管理员"])

    with tab1:
        admins = api.get_admins()
        if not admins:
            st.info(st.session_state.get("api_error") or "暂无管理员")
        else:
            for admin in admins:
                _show_admin_card(admin)

    with tab2:
        with st.form("创建管理员"):
            username = st.text_input("用户名")
            email = st.text_input("邮箱")
            password = st.text_input("密码", type="password")
            st.caption("分配权限：")
            col1, col2, col3 = st.columns(3)
            with col1:
                perm_intel = st.checkbox("情报管理", value=True)
            with col2:
                perm_purchase = st.checkbox("帮抢管理", value=True)
            with col3:
                perm_push = st.checkbox("消息推送")
            submitted = st.form_submit_button("创建管理员", type="primary")
            if submitted:
                if not (username and email and password):
                    st.warning("请填写所有字段")
                    return

                ok, msg = api.create_admin({
                    "username": username,
                    "email": email,
                    "password": password,
                    "can_manage_intelligence": perm_intel,
                    "can_manage_purchase": perm_purchase,
                    "can_push": perm_push,
                })
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


def _show_admin_card(admin: dict):
    """显示管理员卡片"""
    perm_names = {
        "intel": "情报管理",
        "purchase": "帮抢管理",
        "push": "消息推送",
        "admin": "管理员管理",
    }
    perms = admin.get("permissions", {})
    perm_str = "、".join(perm_names[k] for k, v in perms.items() if v) or "无"

    with st.container():
        col1, col2 = st.columns([3, 1])
        with col1:
            role_icon = "👑" if admin.get("is_super_admin") else "🔧"
            st.write(f"{role_icon} **{admin.get('username', '未知')}**")
            st.caption(f"{admin.get('email', '')} | 权限: {perm_str}")
        with col2:
            if not admin.get("is_super_admin"):
                if st.button("删除", key=f"deladm_{admin['id']}"):
                    if api.delete_admin(admin["id"]):
                        st.rerun()
                    else:
                        st.error(st.session_state.get("api_error") or "删除失败")
        st.divider()
