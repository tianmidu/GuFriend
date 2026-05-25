"""
用户管理页面
-----------
超级管理员查看所有普通用户（不含管理员）。
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st
from sqlalchemy import select

from app.core.database import async_session_factory
from app.models.admin import Admin
from app.models.user import User


def show():
    st.title("用户管理")
    st.caption("查看所有普通用户")

    if st.button("刷新", type="primary"):
        st.rerun()

    try:
        users = asyncio.run(_fetch_regular_users())
    except Exception as e:
        st.error(f"加载失败：{e}")
        return

    if not users:
        st.info("暂无普通用户")
        return

    st.subheader(f"共 {len(users)} 个普通用户")

    for user in users:
        with st.container():
            col1, col2, col3 = st.columns([2, 2, 1])
            with col1:
                st.write(f"**{user.username}**")
            with col2:
                st.caption(user.email)
            with col3:
                status = "🟢" if user.is_active else "⚫"
                st.caption(f"{status} {'正常' if user.is_active else '禁用'}")
                st.caption(user.created_at.strftime("%m/%d %H:%M"))
            st.divider()


async def _fetch_regular_users() -> list:
    """获取所有普通用户（不在 admins 表中的用户）"""
    async with async_session_factory() as db:
        # 获取所有管理员 user_id
        admin_result = await db.execute(select(Admin.user_id))
        admin_ids = set(str(uid) for uid in admin_result.scalars().all())

        # 获取所有用户
        user_result = await db.execute(
            select(User).order_by(User.created_at.desc())
        )
        all_users = user_result.scalars().all()

        # 过滤掉管理员
        regular = [u for u in all_users if str(u.id) not in admin_ids]
        return regular
