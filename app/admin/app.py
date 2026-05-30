"""Streamlit application entrypoint."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st

st.set_page_config(page_title="谷友", page_icon="📋", layout="wide")

st.sidebar.title("谷友")
st.sidebar.caption("谷圈情报订阅与社区平台")

perms = st.session_state.get("admin_perms", {})

nav_items = ["用户中心"]
if perms.get("intel"):
    nav_items.append("情报管理")
if perms.get("community"):
    nav_items.append("社区管理")
if perms.get("admin"):
    nav_items.extend(["管理员管理", "用户管理"])

page = st.sidebar.radio("导航", nav_items, index=0)

if page == "用户中心":
    from app.admin.views.user_center import show

    show()
elif page == "情报管理":
    from app.admin.views.intelligence import show

    show()
elif page == "社区管理":
    from app.admin.views.community_mgmt import show

    show()
elif page == "管理员管理":
    from app.admin.views.admin_mgmt import show

    show()
elif page == "用户管理":
    from app.admin.views.user_mgmt import show

    show()
