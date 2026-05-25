"""
用户管理页面
-----------
超级管理员查看所有普通用户。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st

from app.admin.api_client import api


def show():
    st.title("用户管理")
    st.caption("查看所有普通用户")

    if st.button("刷新", type="primary"):
        st.rerun()

    users = api.get_regular_users()
    if not users:
        st.info(st.session_state.get("api_error") or "暂无普通用户")
        return

    st.subheader(f"共 {len(users)} 个普通用户")

    for user in users:
        with st.container():
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.write(f"**{user.get('username', '')}**")
            with col2:
                st.caption(user.get("email", ""))
            with col3:
                status = "🟢" if user.get("is_active") else "⚫"
                st.caption(f"{status} {'正常' if user.get('is_active') else '禁用'}")
                created_at = user.get("created_at", "")
                if created_at:
                    st.caption(created_at[5:16].replace("T", " "))
            st.divider()
