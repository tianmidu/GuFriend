"""
管理员管理页面
-------------
仅超级管理员可见。创建、查看、删除管理员，分配权限。
"""

import asyncio
import sys
import uuid as _uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st
from sqlalchemy import select

from app.core.database import async_session_factory
from app.core.security import hash_password
from app.models.admin import Admin, AdminRole
from app.models.user import User


def show():
    st.title("管理员管理")
    st.caption("创建管理员账号并分配权限")

    tab1, tab2 = st.tabs(["管理员列表", "创建管理员"])

    with tab1:
        admins = asyncio.run(_fetch_admins())
        if not admins:
            st.info("暂无其他管理员")
        else:
            for a in admins:
                _show_admin_card(a)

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
                if username and email and password:
                    try:
                        ok, msg = asyncio.run(_create_admin(
                            username, email, password, perm_intel, perm_purchase, perm_push
                        ))
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    except Exception as e:
                        st.error(f"创建失败：{e}")
                else:
                    st.warning("请填写所有字段")


def _show_admin_card(admin):
    """显示管理员卡片"""
    perm_names = {"intel": "情报管理", "purchase": "帮抢管理", "push": "消息推送", "admin": "管理员管理"}
    perms = admin.all_permissions
    perm_str = "、".join(perm_names[k] for k, v in perms.items() if v)

    # 尝试获取用户名
    try:
        username = asyncio.run(_get_username(str(admin.user_id)))
    except Exception:
        username = str(admin.user_id)[:8]

    with st.container():
        col1, col2 = st.columns([3, 1])
        with col1:
            role_icon = "👑" if admin.is_super_admin else "🔧"
            st.write(f"{role_icon} **{username}**")
            st.caption(f"权限: {perm_str}")
        with col2:
            if not admin.is_super_admin:
                if st.button("删除", key=f"deladm_{admin.id}"):
                    try:
                        asyncio.run(_delete_admin(str(admin.id)))
                        st.rerun()
                    except Exception as e:
                        st.error(f"删除失败：{e}")
        st.divider()


async def _fetch_admins() -> list:
    async with async_session_factory() as db:
        result = await db.execute(select(Admin))
        return list(result.scalars().all())


async def _create_admin(
    username: str, email: str, password: str,
    can_intel: bool, can_purchase: bool, can_push: bool,
) -> tuple:
    """创建管理员，返回 (成功, 消息)"""
    async with async_session_factory() as db:
        r = await db.execute(select(User).where(User.username == username))
        if r.scalar_one_or_none():
            return False, "用户名已存在"

        user = User(username=username, email=email, password_hash=hash_password(password))
        db.add(user)
        await db.flush()

        admin = Admin(
            user_id=user.id,  # 直接用 UUID 对象，不用 str()
            role=AdminRole.ADMIN,
            can_manage_intelligence=can_intel,
            can_manage_purchase=can_purchase,
            can_push=can_push,
        )
        db.add(admin)
        await db.commit()
        return True, f"管理员 {username} 创建成功"


async def _get_username(user_id: str) -> str:
    """根据 user_id 获取用户名"""
    from app.models.user import User
    async with async_session_factory() as db:
        uid = _uuid.UUID(user_id)
        result = await db.execute(select(User).where(User.id == uid))
        user = result.scalar_one_or_none()
        return user.username if user else "未知"


async def _delete_admin(admin_id: str):
    sid = _uuid.UUID(admin_id)
    async with async_session_factory() as db:
        result = await db.execute(select(Admin).where(Admin.id == sid))
        admin = result.scalar_one_or_none()
        if admin and not admin.is_super_admin:
            # 同时删除关联用户
            uid = _uuid.UUID(str(admin.user_id))
            user_result = await db.execute(select(User).where(User.id == uid))
            user = user_result.scalar_one_or_none()
            if user:
                await db.delete(user)
            await db.delete(admin)
            await db.commit()
