"""
推送管理页面
-----------
管理员手动发送推送通知。
"""

import streamlit as st


def show():
    st.title("推送管理")
    st.caption("手动向用户发送推送通知")

    st.info("推送管理功能将在接入 FCM 后启用。当前通知系统已自动运行（情报发布时自动匹配推送）。")
