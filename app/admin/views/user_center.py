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


def show():
    st.title("谷友用户中心")
    st.caption("情报浏览、订阅、通知和帮抢")

    _init_session()
    if not st.session_state.get("user_id"):
        _show_auth()
        return

    is_admin_user = st.session_state.get("is_admin", False)
    _show_sidebar()
    _show_purchase_dialog()

    section = st.radio(
        "栏目",
        ["情报浏览", "我的订阅", "我的通知", "我的帮抢"],
        horizontal=True,
        label_visibility="collapsed",
        key="user_center_section",
    )
    if section == "情报浏览":
        _show_intelligence_browser(is_admin_user)
    elif section == "我的订阅":
        _show_subscriptions()
    elif section == "我的通知":
        _show_notifications()
    elif section == "我的帮抢":
        _show_purchases()


def _init_session() -> None:
    defaults = {
        "token": "",
        "user_id": "",
        "username": "",
        "help_intel_id": "",
        "help_product": "",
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
            "help_intel_id",
            "help_product",
            "is_admin",
            "admin_perms",
            "user_info",
        ]:
            st.session_state.pop(key, None)
        st.rerun()


def _show_purchase_dialog() -> None:
    if not st.session_state.get("help_intel_id"):
        return

    with st.form("purchase_help_form"):
        st.subheader("帮我抢")
        st.caption(f"商品：{st.session_state.help_product}")
        qty = st.number_input("数量", min_value=1, max_value=99, value=1)
        contact = st.text_input("联系方式", placeholder="QQ / 微信 / 手机号")
        note = st.text_area("备注")
        submit_col, cancel_col = st.columns(2)
        with submit_col:
            if st.form_submit_button("提交帮抢", type="primary", use_container_width=True):
                if not contact.strip():
                    st.warning("请填写联系方式")
                    return
                ok = api.submit_purchase(
                    st.session_state.help_product,
                    qty,
                    contact.strip(),
                    note,
                    intelligence_id=st.session_state.help_intel_id,
                )
                if ok:
                    st.success("帮抢请求已提交")
                    st.session_state.help_intel_id = ""
                    st.session_state.help_product = ""
                    st.rerun()
                else:
                    st.error(st.session_state.get("api_error") or "提交失败")
        with cancel_col:
            if st.form_submit_button("取消", use_container_width=True):
                st.session_state.help_intel_id = ""
                st.session_state.help_product = ""
                st.rerun()


def _show_intelligence_browser(is_admin_user: bool) -> None:
    status = "published"
    if is_admin_user:
        label = st.radio("范围", ["已发布", "草稿"], horizontal=True)
        status = "draft" if label == "草稿" else "published"

    subscriptions = api.get_subscriptions()
    only_mine = status == "published" and st.checkbox("只看我的订阅匹配", value=True)
    items = api.get_intelligence(status)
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


def _show_purchases() -> None:
    purchases = api.get_purchases()
    st.caption(f"共 {len(purchases)} 条帮抢记录")
    if not purchases:
        st.info("还没有帮抢记录")
        return
    for purchase in purchases:
        status = purchase.get("status")
        status_label = {
            "pending": "待处理",
            "accepted": "已接单",
            "processing": "处理中",
            "completed": "已完成",
            "failed": "失败",
            "cancelled": "已取消",
        }.get(status, status)
        st.markdown(f"**{purchase.get('product_name', '')}**")
        parts = [f"状态：{status_label}", f"数量：{purchase.get('quantity', '')}"]
        if purchase.get("contact_info"):
            parts.append(f"联系：{purchase['contact_info']}")
        st.caption(" | ".join(parts))
        if status == "pending" and st.button("取消", key=f"cancel_purchase_{purchase['id']}"):
            api.cancel_purchase(purchase["id"])
            st.success("已取消")
            st.rerun()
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
    st.caption(" | ".join(parts))
    if item.get("description"):
        st.write(item["description"][:300])
    if item.get("source_url"):
        st.caption(item["source_url"])

    if status == "published":
        if st.button("帮我抢", key=f"help_{item.get('id')}", type="primary"):
            st.session_state.help_intel_id = item.get("id", "")
            st.session_state.help_product = title
            st.rerun()
    elif is_admin_user and st.button("发布", key=f"publish_from_user_center_{item.get('id')}"):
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
