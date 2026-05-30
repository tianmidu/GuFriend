"""Community management page."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st

from app.admin.api_client import api

POST_TYPE_LABELS = {
    "unboxing": "开箱",
    "showcase": "晒柜",
    "itabag": "痛包",
    "cos": "Cosplay",
}
STATUS_LABELS = {
    "active": "正常",
    "banned": "已封禁",
}


def show():
    st.title("社区管理")
    st.caption("管理圈子、查看帖子并处理违规内容")

    tab_circles, tab_posts = st.tabs(["圈子管理", "帖子审核"])

    with tab_circles:
        _show_circle_management()

    with tab_posts:
        _show_post_moderation()


def _show_circle_management() -> None:
    with st.form("create_circle_form"):
        st.subheader("新增圈子")
        name = st.text_input("圈子名称", placeholder="例如 原神 / 恋与深空 / KPOP")
        icon_url = st.text_input("图标 URL", placeholder="https://example.com/icon.png")
        submitted = st.form_submit_button("新增圈子", type="primary")
        if submitted:
            if not name.strip():
                st.warning("请输入圈子名称")
                return
            if api.create_community_circle(name.strip(), icon_url.strip() or None):
                st.success("圈子已创建")
                st.rerun()
            else:
                st.error(st.session_state.get("api_error") or "创建失败")

    st.divider()
    circles = api.get_community_circles()
    st.subheader(f"当前启用圈子：{len(circles)}")
    if not circles:
        st.info(st.session_state.get("api_error") or "暂无圈子")
        return

    for circle in circles:
        with st.container():
            st.write(f"**{circle.get('name', '')}**")
            if circle.get("icon_url"):
                st.caption(circle["icon_url"])
            st.caption(f"ID: {circle.get('id', '')}")
            st.divider()


def _show_post_moderation() -> None:
    circles = api.get_community_circles()
    circle_options = {"全部圈子": ""}
    circle_options.update({circle.get("name", ""): circle.get("id", "") for circle in circles})

    col_status, col_circle, col_refresh = st.columns([1, 2, 0.7])
    with col_status:
        status_label = st.selectbox("状态", ["全部", "正常", "已封禁"])
    with col_circle:
        circle_label = st.selectbox("圈子", list(circle_options.keys()))
    with col_refresh:
        st.caption("")
        if st.button("刷新", use_container_width=True):
            st.rerun()

    status_value = {"全部": None, "正常": "active", "已封禁": "banned"}[status_label]
    circle_id = circle_options[circle_label] or None
    data = api.get_community_posts(status=status_value, circle_id=circle_id, page_size=100)
    posts = data.get("items", [])
    st.caption(f"共 {data.get('total', len(posts))} 条帖子")

    if not posts:
        st.info(st.session_state.get("api_error") or "暂无帖子")
        return

    circle_names = {circle.get("id"): circle.get("name", "") for circle in circles}
    for post in posts:
        _show_post_card(post, circle_names)


def _show_post_card(post: dict, circle_names: dict) -> None:
    status = post.get("status", "")
    post_type = post.get("post_type", "")
    circle_name = circle_names.get(post.get("circle_id"), post.get("circle_id", ""))

    with st.container():
        title_col, action_col = st.columns([4, 1])
        with title_col:
            st.write(f"**{post.get('title', '')}**")
            meta = [
                f"圈子：{circle_name}",
                f"类型：{POST_TYPE_LABELS.get(post_type, post_type)}",
                f"状态：{STATUS_LABELS.get(status, status)}",
            ]
            if post.get("created_at"):
                meta.append(f"时间：{post['created_at'][:16].replace('T', ' ')}")
            st.caption(" | ".join(meta))
        with action_col:
            if status != "banned":
                if st.button("封禁", key=f"ban_post_{post['id']}", type="primary"):
                    if api.ban_community_post(post["id"]):
                        st.success("已封禁")
                        st.rerun()
                    else:
                        st.error(st.session_state.get("api_error") or "封禁失败")
            else:
                st.caption("已处理")

        if post.get("content"):
            st.write(post["content"][:300])
        media_urls = post.get("media_urls") or []
        if media_urls:
            st.caption("图片：" + "，".join(media_urls[:3]))
        st.caption(f"帖子ID: {post.get('id', '')}")
        st.divider()
