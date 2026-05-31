"""User center Streamlit views."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st

from app.admin.api_client import api

SUBSCRIPTION_TYPES = ["ip", "character", "shop", "keyword"]
SUBSCRIPTION_LABELS = {
    "ip": "IP",
    "character": "角色",
    "shop": "店铺",
    "keyword": "关键词",
}
EVENT_LABELS = {
    "new_release": "新品",
    "restock": "补货",
    "collab": "联动",
    "popup": "快闪",
    "other": "其他",
}


def _short_time(value: str | None) -> str:
    if not value:
        return "-"
    return value[:16].replace("T", " ")
INTEL_SORT_LABELS = {
    "created_at": "采集/创建时间",
    "release_time": "发售时间",
    "source": "来源",
}
SORT_ORDER_LABELS = {
    "desc": "降序",
    "asc": "升序",
}
POST_TYPE_LABELS = {
    "unboxing": "开箱",
    "showcase": "晒柜",
    "itabag": "痛包",
    "cos": "Cosplay",
}


def show():
    st.title("谷友用户中心")
    st.caption("情报浏览、订阅和通知")

    _init_session()
    if not st.session_state.get("user_id"):
        _show_auth()
        return

    is_admin_user = st.session_state.get("is_admin", False)
    _show_sidebar()

    section = st.radio(
        "栏目",
        ["情报浏览", "社区", "我的订阅", "我的通知"],
        horizontal=True,
        label_visibility="collapsed",
        key="user_center_section",
    )
    if section == "情报浏览":
        _show_intelligence_browser(is_admin_user)
    elif section == "社区":
        _show_community()
    elif section == "我的订阅":
        _show_subscriptions()
    elif section == "我的通知":
        _show_notifications()


def _init_session() -> None:
    defaults = {
        "token": "",
        "user_id": "",
        "username": "",
        "sub_form_key": 0,
        "is_admin": False,
        "admin_perms": {},
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _show_auth() -> None:
    login_tab, register_tab = st.tabs(["登录", "注册"])

    with login_tab:
        with st.form("login_form"):
            account = st.text_input("用户名或邮箱", key="login_account")
            password = st.text_input("密码", type="password", key="login_pwd")
            submitted = st.form_submit_button("登录", type="primary", use_container_width=True)
            if submitted:
                if not account or not password:
                    st.warning("请填写用户名和密码")
                    return
                result = api.login(account, password)
                if not result:
                    st.error(st.session_state.get("api_error") or "用户名或密码错误")
                    return
                st.session_state.user_id = result["user_id"]
                st.session_state.username = result["username"]
                perms = api.get_my_permissions()
                st.session_state.is_admin = perms.get("is_admin", False)
                st.session_state.admin_perms = perms.get("permissions", {})
                st.session_state.pop("user_info", None)
                st.success(f"欢迎回来，{result['username']}")
                st.rerun()

    with register_tab:
        with st.form("register_form"):
            username = st.text_input("用户名", key="reg_user")
            email = st.text_input("邮箱", key="reg_email")
            password = st.text_input("密码", type="password", key="reg_pwd")
            favorite_ip = st.text_input("关注的 IP", key="reg_favorite_ip", placeholder="例如 原神 / Azur Lane")
            circle = st.text_input("所在圈子", key="reg_circle", placeholder="例如 谷圈 / 手办 / 二次元")
            keyword_text = st.text_input("初始关注词（最多 3 个，用逗号分隔）", key="reg_keywords")
            submitted = st.form_submit_button("注册", type="primary", use_container_width=True)
            if submitted:
                if not username or not email or not password:
                    st.warning("请填写所有字段")
                    return
                keywords = [
                    word.strip()
                    for word in keyword_text.replace("，", ",").split(",")
                    if word.strip()
                ][:3]
                result = api.register(username, email, password, favorite_ip, circle, keywords)
                if not result:
                    st.error(st.session_state.get("api_error") or "注册失败")
                    return
                st.session_state.user_id = result["user_id"]
                st.session_state.username = result["username"]
                st.session_state.pop("user_info", None)
                st.success("注册成功")
                st.rerun()


def _show_sidebar() -> None:
    st.sidebar.success(f"已登录：{st.session_state.username}")
    user_data = st.session_state.get("user_info")
    if not user_data:
        user_data = api.get_me()
        if user_data:
            st.session_state.user_info = user_data
    if user_data:
        st.sidebar.caption(f"邮箱：{user_data.get('email', '')}")
        st.sidebar.caption(f"注册时间：{user_data.get('created_at', '')[:10]}")

    with st.sidebar.expander("修改密码"):
        old_pwd = st.text_input("旧密码", type="password", key="sidebar_old_pwd")
        new_pwd = st.text_input("新密码", type="password", key="sidebar_new_pwd")
        if st.button("确认修改", key="sidebar_chpwd"):
            if not old_pwd or not new_pwd:
                st.warning("请填写新旧密码")
            elif api.update_me({"old_password": old_pwd, "password": new_pwd}):
                st.success("密码修改成功")
            else:
                st.error(st.session_state.get("api_error") or "修改失败")

    if st.sidebar.button("退出登录"):
        for key in [
            "token",
            "user_id",
            "username",
            "is_admin",
            "admin_perms",
            "user_info",
        ]:
            st.session_state.pop(key, None)
        st.rerun()


def _show_intelligence_browser(is_admin_user: bool) -> None:
    status = "published"
    if is_admin_user:
        label = st.radio("范围", ["已发布", "草稿"], horizontal=True)
        status = "draft" if label == "草稿" else "published"

    sort_col, order_col = st.columns([1.2, 0.8])
    with sort_col:
        sort_by = st.selectbox(
            "排序规则",
            options=list(INTEL_SORT_LABELS.keys()),
            format_func=lambda value: INTEL_SORT_LABELS[value],
            key="user_intel_sort_by",
        )
    with order_col:
        sort_order = st.selectbox(
            "方向",
            options=list(SORT_ORDER_LABELS.keys()),
            format_func=lambda value: SORT_ORDER_LABELS[value],
            key="user_intel_sort_order",
        )

    subscriptions = api.get_subscriptions()
    only_mine = status == "published" and st.checkbox("只看我的订阅匹配", value=True)
    items = api.get_intelligence(status, sort_by=sort_by, sort_order=sort_order)
    if only_mine:
        items = [item for item in items if _matches_subscriptions(item, subscriptions)]

    if not items:
        st.info("暂无匹配情报")
        return

    st.caption(f"共 {len(items)} 条")
    for item in items:
        _show_intelligence_card(item, status, is_admin_user)


def _matches_subscriptions(item: dict, subscriptions: list[dict]) -> bool:
    active_subs = [sub for sub in subscriptions if sub.get("is_active")]
    if not active_subs:
        return False

    title = item.get("title") or ""
    desc = item.get("description") or ""
    search_text = f"{title} {desc}".casefold()
    field_map = {
        "ip": item.get("ip_name") or "",
        "character": item.get("character_name") or "",
        "shop": item.get("shop_name") or "",
    }
    all_text = " ".join(
        str(item.get(key) or "")
        for key in [
            "title",
            "description",
            "ip_name",
            "character_name",
            "shop_name",
            "product_type",
            "source_url",
        ]
    ).casefold()
    for sub in active_subs:
        sub_type = sub.get("sub_type")
        value = str(sub.get("sub_value") or "").strip()
        if not value:
            continue
        value_key = value.casefold()
        if value_key in all_text or (sub_type == "keyword" and value_key in search_text):
            return True
        if sub_type in field_map and field_map[sub_type].casefold() == value_key:
            return True
    return False


def _show_subscriptions() -> None:
    subs = api.get_subscriptions()
    st.caption(f"共 {len(subs)} 个订阅")

    col_type, col_val, col_start, col_end, col_btn = st.columns([0.8, 1.2, 0.7, 0.7, 0.6])
    with col_type:
        sub_type = st.selectbox(
            "类型",
            options=SUBSCRIPTION_TYPES,
            format_func=lambda value: f"{SUBSCRIPTION_LABELS.get(value, value)}订阅",
            key=f"new_sub_type_{st.session_state.sub_form_key}",
        )
    with col_val:
        sub_value = st.text_input(
            "订阅内容",
            key=f"new_sub_val_{st.session_state.sub_form_key}",
            placeholder="例如 原神 / Azur Lane / 初音未来",
        )
    with col_start:
        time_start = st.date_input(
            "起始",
            value=None,
            key=f"new_time_start_{st.session_state.sub_form_key}",
            format="YYYY-MM-DD",
        )
    with col_end:
        time_end = st.date_input(
            "终止",
            value=None,
            key=f"new_time_end_{st.session_state.sub_form_key}",
            format="YYYY-MM-DD",
        )
    with col_btn:
        st.caption("")
        if st.button("添加", key=f"add_sub_{st.session_state.sub_form_key}", type="primary"):
            if not sub_value.strip():
                st.warning("请输入订阅内容")
            elif api.add_subscription(sub_type, sub_value.strip(), time_start, time_end):
                st.success("已添加")
                st.session_state.sub_form_key += 1
                st.rerun()
            else:
                st.error(st.session_state.get("api_error") or "添加失败")

    st.divider()
    if not subs:
        st.info("还没有订阅")
        return

    for sub in subs:
        info_col, toggle_col, delete_col = st.columns([3, 1, 1])
        with info_col:
            state = "启用" if sub.get("is_active") else "暂停"
            label = SUBSCRIPTION_LABELS.get(sub.get("sub_type"), sub.get("sub_type"))
            st.write(f"**{label}**：{sub.get('sub_value')} · {state}")
        with toggle_col:
            button_label = "禁用" if sub.get("is_active") else "启用"
            if st.button(button_label, key=f"toggle_sub_{sub['id']}"):
                api.toggle_subscription(sub["id"], not sub.get("is_active"))
                st.rerun()
        with delete_col:
            if st.button("删除", key=f"delete_sub_{sub['id']}"):
                api.delete_subscription(sub["id"])
                st.rerun()


def _show_notifications() -> None:
    notifs = api.get_notifications()
    st.caption(f"共 {len(notifs)} 条通知")
    if not notifs:
        st.info("暂无通知。订阅匹配的情报发布后会出现在这里。")
        return
    for notif in notifs:
        _show_notification_card(notif)


def _show_community() -> None:
    circles = api.get_community_circles()
    if not circles:
        st.info("暂无可用圈子。请等待社区管理员创建圈子。")
        return

    circle_names = {circle["name"]: circle for circle in circles}
    circle_name = st.selectbox("圈子", list(circle_names.keys()))
    circle = circle_names[circle_name]

    with st.expander("发布图文帖子", expanded=False):
        with st.form("community_post_form"):
            post_type = st.selectbox(
                "分类",
                options=list(POST_TYPE_LABELS.keys()),
                format_func=lambda value: POST_TYPE_LABELS.get(value, value),
            )
            title = st.text_input("标题", max_chars=200)
            content = st.text_area("正文")
            media_text = st.text_area("图片 URL", placeholder="每行一个图片链接")
            submitted = st.form_submit_button("发布", type="primary")
            if submitted:
                urls = [line.strip() for line in media_text.splitlines() if line.strip()]
                if not title.strip():
                    st.warning("请输入标题")
                    return
                if api.create_community_post(
                    circle_id=circle["id"],
                    post_type=post_type,
                    title=title.strip(),
                    content=content.strip(),
                    media_urls=urls,
                ):
                    st.success("已发布")
                    st.rerun()
                else:
                    st.error(st.session_state.get("api_error") or "发布失败")

    post_filter_label = st.radio(
        "分类筛选",
        ["全部", *POST_TYPE_LABELS.values()],
        horizontal=True,
    )
    reverse_labels = {label: value for value, label in POST_TYPE_LABELS.items()}
    post_type = reverse_labels.get(post_filter_label)
    feed = api.get_circle_feed(circle["id"], post_type=post_type, page_size=50)
    posts = feed.get("items", [])

    st.caption(f"共 {feed.get('total', len(posts))} 条帖子")
    if not posts:
        st.info("这个圈子还没有帖子")
        return

    for post in posts:
        _show_community_post(post)


def _show_community_post(post: dict) -> None:
    st.markdown(f"**{post.get('title', '')}**")
    post_type = post.get("post_type", "")
    parts = [POST_TYPE_LABELS.get(post_type, post_type)]
    if post.get("created_at"):
        parts.append(post["created_at"][:16].replace("T", " "))
    st.caption(" | ".join(parts))
    if post.get("content"):
        st.write(post["content"])
    media_urls = post.get("media_urls") or []
    if media_urls:
        st.caption("图片：" + "，".join(media_urls[:3]))
    st.divider()


def _show_intelligence_card(item: dict, status: str, is_admin_user: bool) -> None:
    title = item.get("title") or ""
    st.markdown(f"**{title}**")
    parts = []
    if item.get("source"):
        parts.append(f"来源：{item['source']}")
    if item.get("ip_name"):
        parts.append(f"IP：{item['ip_name']}")
    if item.get("character_name"):
        parts.append(f"角色：{item['character_name']}")
    if item.get("shop_name"):
        parts.append(f"店铺：{item['shop_name']}")
    if item.get("event_type"):
        parts.append(EVENT_LABELS.get(item["event_type"], item["event_type"]))
    if item.get("release_time"):
        parts.append(f"发售：{item['release_time'][:10]}")
    parts.append(f"入库：{_short_time(item.get('created_at'))}")
    parts.append(f"发布：{_short_time(item.get('published_at'))}")
    parts.append(f"归档：{_short_time(item.get('archived_at'))}")
    st.caption(" | ".join(parts))
    if item.get("description"):
        st.write(item["description"][:300])
    if item.get("source_url"):
        st.caption(item["source_url"])

    if status == "draft" and is_admin_user and st.button("发布", key=f"publish_from_user_center_{item.get('id')}"):
        api.publish_intelligence(item["id"])
        st.rerun()
    st.divider()


def _show_notification_card(notif: dict) -> None:
    st.markdown(f"**{notif.get('title', '')}**")
    if notif.get("body"):
        st.caption(notif["body"])
    if notif.get("status") != "read" and st.button("标为已读", key=f"read_{notif['id']}"):
        api.mark_read(notif["id"])
        st.rerun()
    st.divider()
