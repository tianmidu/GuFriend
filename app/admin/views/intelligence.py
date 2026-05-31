"""Intelligence review and crawler management views."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st

from app.admin.api_client import api

EVENT_TYPES = ["new_release", "restock", "collab", "popup", "other"]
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


def show():
    st.title("情报管理")
    section = st.radio(
        "栏目",
        ["情报审核", "手动导入", "爬虫管理"],
        horizontal=True,
        label_visibility="collapsed",
        key="intel_admin_section",
    )
    if section == "情报审核":
        _show_intel_tab()
    elif section == "手动导入":
        _show_manual_import_tab()
    else:
        _show_crawler_tab()


def _show_intel_tab():
    st.caption("查看和管理情报，支持筛选和状态修改")

    c1, c2, c3, c4, c5 = st.columns([1, 1, 1.2, 0.8, 1])
    with c1:
        status_filter = st.selectbox(
            "状态筛选",
            options=["published", "draft", "archived"],
            format_func=lambda x: {"published": "已发布", "draft": "草稿", "archived": "已归档"}.get(x, x),
            key="status_filter",
        )
    with c2:
        event_filter = st.selectbox(
            "事件类型",
            options=["全部"] + EVENT_TYPES,
            format_func=lambda x: {"全部": "全部", **EVENT_LABELS}.get(x, x),
            key="event_filter",
        )
    with c3:
        sort_by = st.selectbox(
            "排序规则",
            options=list(INTEL_SORT_LABELS.keys()),
            format_func=lambda value: INTEL_SORT_LABELS[value],
            key="admin_intel_sort_by",
        )
    with c4:
        sort_order = st.selectbox(
            "方向",
            options=list(SORT_ORDER_LABELS.keys()),
            format_func=lambda value: SORT_ORDER_LABELS[value],
            key="admin_intel_sort_order",
        )
    with c5:
        st.caption("")
        if st.button("刷新", key="refresh_intel", type="primary"):
            st.session_state.pop("api_cache", None)
            st.rerun()

    items = api.get_intelligence(status_filter, sort_by=sort_by, sort_order=sort_order)
    if event_filter != "全部":
        items = [item for item in items if item.get("event_type") == event_filter]

    if not items:
        st.info(st.session_state.get("api_error") or "暂无情报")
        return

    st.subheader(f"共 {len(items)} 条")
    for item in items:
        status_label = {"draft": "[草稿]", "published": "[已发布]", "archived": "[归档]"}.get(item.get("status"), "")
        st.markdown(f"{status_label} **{item.get('title', '')}**")

        parts = []
        if item.get("source"):
            parts.append(f"来源: {item['source']}")
        if item.get("ip_name"):
            parts.append(f"IP: {item['ip_name']}")
        if item.get("character_name"):
            parts.append(f"角色: {item['character_name']}")
        if item.get("event_type"):
            parts.append(EVENT_LABELS.get(item["event_type"], item["event_type"]))
        if item.get("release_time"):
            parts.append(f"发售: {item['release_time'][:10]}")
        parts.append(f"入库: {_short_time(item.get('created_at'))}")
        parts.append(f"发布: {_short_time(item.get('published_at'))}")
        parts.append(f"归档: {_short_time(item.get('archived_at'))}")
        if item.get("ai_confidence") is not None:
            parts.append(f"置信度: {item['ai_confidence']:.0%}")
        st.caption(" | ".join(parts))

        if item.get("source_url"):
            st.caption(item["source_url"])

        _, action_col = st.columns([4, 1])
        with action_col:
            if item.get("status") == "draft":
                if st.button("发布", key=f"pub_{item['id']}", type="primary"):
                    api.publish_intelligence(item["id"])
                    st.rerun()
            elif item.get("status") == "published":
                if st.button("归档", key=f"arch_{item['id']}"):
                    api.archive_intelligence(item["id"])
                    st.rerun()
        st.divider()


def _show_manual_import_tab():
    st.caption("AmiAmi 被验证或系统错误挡住时，可以先手动录入为草稿，再审核发布")

    with st.form("manual_intelligence_import"):
        title = st.text_input("标题", max_chars=500)
        source_url = st.text_input("来源链接", placeholder="https://www.amiami.com/...")
        description = st.text_area("描述/备注")

        c1, c2 = st.columns(2)
        with c1:
            event_type = st.selectbox(
                "事件类型",
                options=EVENT_TYPES,
                format_func=lambda value: EVENT_LABELS.get(value, value),
            )
            ip_name = st.text_input("IP 名称", placeholder="例如 Azur Lane / 原神")
            shop_name = st.text_input("店铺/平台", placeholder="例如 AmiAmi")
        with c2:
            character_name = st.text_input("角色名称")
            product_type = st.text_input("商品类型", placeholder="例如 手办 / 吧唧 / 亚克力")
            image_text = st.text_area("图片 URL", placeholder="每行一个图片链接")

        submitted = st.form_submit_button("保存为草稿", type="primary")
        if submitted:
            if not title.strip():
                st.warning("请输入标题")
                return

            images = [line.strip() for line in image_text.splitlines() if line.strip()]
            data = {
                "title": title.strip(),
                "description": description.strip() or None,
                "source_url": source_url.strip() or None,
                "images": images or None,
                "event_type": event_type,
                "ip_name": ip_name.strip() or None,
                "character_name": character_name.strip() or None,
                "shop_name": shop_name.strip() or None,
                "product_type": product_type.strip() or None,
            }
            if api.create_intelligence(data):
                st.success("已保存为草稿，请到“情报审核”中确认后发布")
                st.rerun()
            else:
                st.error(st.session_state.get("api_error") or "保存失败")

    st.divider()
    st.subheader("AmiAmi 单页导入")
    st.caption("你手动打开一个 AmiAmi 商品页后，复制页面源码/HTML 粘贴到这里，系统会自动提取标题、链接、图片并保存为草稿。")
    _init_amiami_html_history()
    nav_prev, nav_next, nav_new = st.columns(3)
    with nav_prev:
        if st.button("上一个", use_container_width=True):
            _move_amiami_html_history(-1)
            st.rerun()
    with nav_next:
        if st.button("下一个", use_container_width=True):
            _move_amiami_html_history(1)
            st.rerun()
    with nav_new:
        if st.button("新网页", type="primary", use_container_width=True):
            st.session_state.amiami_html_text = ""
            st.session_state.amiami_html_ip = ""
            st.rerun()

    history = st.session_state.get("amiami_html_history", [])
    if history:
        st.caption(f"历史记录 {st.session_state.amiami_html_index + 1}/{len(history)}")

    with st.form("amiami_html_import"):
        ip_name = st.text_input(
            "默认 IP 名称",
            key="amiami_html_ip",
            placeholder="例如 Azur Lane / Daiblos Core；不知道可以留空",
        )
        html_text = st.text_area(
            "AmiAmi 商品页 HTML",
            height=260,
            key="amiami_html_text",
            placeholder="把一个 AmiAmi 商品详情页的 HTML 粘贴到这里",
        )
        submitted = st.form_submit_button("解析并保存为草稿", type="primary")
        if submitted:
            if len(html_text.strip()) < 20:
                st.warning("请粘贴完整一点的 HTML 内容")
                return
            _remember_amiami_html_page(html_text, ip_name)
            result = api.import_amiami_html(
                html_text,
                ip_name=ip_name.strip() or None,
            )
            if result:
                st.success(
                    f"已创建 {result.get('created_count', 0)} 条草稿，"
                    f"跳过重复 {result.get('skipped_count', 0)} 条"
                )
                for item in result.get("items", [])[:1]:
                    st.write(f"- {item.get('title', '')}")
            else:
                st.error(st.session_state.get("api_error") or "HTML 导入失败")


def _init_amiami_html_history() -> None:
    st.session_state.setdefault("amiami_html_history", [])
    st.session_state.setdefault("amiami_html_index", -1)
    st.session_state.setdefault("amiami_html_text", "")
    st.session_state.setdefault("amiami_html_ip", "")


def _remember_amiami_html_page(html_text: str, ip_name: str) -> None:
    history = st.session_state.setdefault("amiami_html_history", [])
    entry = {"html": html_text, "ip_name": ip_name}
    if not history or history[-1]["html"] != html_text:
        history.append(entry)
    st.session_state.amiami_html_index = len(history) - 1


def _move_amiami_html_history(step: int) -> None:
    history = st.session_state.get("amiami_html_history", [])
    if not history:
        return
    index = st.session_state.get("amiami_html_index", len(history) - 1)
    index = max(0, min(len(history) - 1, index + step))
    st.session_state.amiami_html_index = index
    st.session_state.amiami_html_text = history[index].get("html", "")
    st.session_state.amiami_html_ip = history[index].get("ip_name", "")


def _show_crawler_tab():
    st.caption("管理各平台爬虫开关、间隔、后台运行和停止")

    configs = api.get_crawlers()
    if not configs:
        st.info(st.session_state.get("api_error") or "暂无爬虫")
        return

    for cfg in configs:
        name = cfg["crawler_name"]
        c1, c2, c3, c4, c5 = st.columns([1.4, 0.9, 0.7, 0.7, 0.7])
        with c1:
            st.write(f"**{name}**")
        with c2:
            new_int = st.number_input(
                "间隔(分)",
                value=int(cfg["interval_minutes"]),
                min_value=1,
                max_value=1440,
                key=f"interval_{name}",
            )
        with c3:
            st.caption("启用中" if cfg["is_enabled"] else "已关闭")
        with c4:
            if st.button("保存", key=f"save_interval_{name}"):
                if api.update_crawler(name, {"interval_minutes": new_int}):
                    st.success("已保存")
                    st.rerun()
                else:
                    st.error(st.session_state.get("api_error") or "保存失败")
        with c5:
            btn = "关闭" if cfg["is_enabled"] else "开启"
            if st.button(btn, key=f"toggle_{name}"):
                api.update_crawler(name, {"is_enabled": not cfg["is_enabled"]})
                st.rerun()
        st.divider()

    st.subheader("搜索关键词")
    keyword_target = st.selectbox(
        "关键词所属爬虫",
        [c["crawler_name"] for c in configs],
        key="keyword_target",
    )
    keywords = api.get_crawler_keywords(keyword_target)
    add_col, button_col = st.columns([3, 1])
    with add_col:
        new_keyword = st.text_input(
            "手动添加关键词",
            key="new_crawler_keyword",
            placeholder="例如 原神 / Azur Lane / 初音未来",
        )
    with button_col:
        st.caption("")
        if st.button("添加关键词", type="primary", use_container_width=True):
            if not new_keyword.strip():
                st.warning("请输入关键词")
            elif api.add_crawler_keyword(keyword_target, new_keyword.strip()):
                st.success("已添加")
                st.rerun()
            else:
                st.error(st.session_state.get("api_error") or "添加失败")

    if not keywords:
        st.info("暂无搜索关键词。爬虫会等待用户订阅或管理员手动添加关键词。")
    else:
        for row in keywords:
            label = "用户订阅" if row.get("source_type") == "subscription" else "管理员添加"
            info_col, delete_col = st.columns([4, 1])
            with info_col:
                st.write(f"**{row.get('keyword')}** · {label}")
            with delete_col:
                if row.get("source_type") == "manual" and row.get("id"):
                    if st.button("删除", key=f"delete_keyword_{row['id']}"):
                        api.delete_crawler_keyword(row["id"])
                        st.rerun()

    st.divider()
    st.subheader("手动运行")
    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
    with c1:
        run_target = st.selectbox(
            "选择爬虫",
            [c["crawler_name"] for c in configs],
            key="run_target",
        )
    with c2:
        st.caption("")
        if st.button("后台运行", type="primary", use_container_width=True):
            result = api.run_crawler_background(run_target)
            if result and result.get("accepted"):
                st.success(result.get("message", "爬虫已开始后台运行"))
                st.rerun()
            elif result:
                st.warning(result.get("message", "爬虫未启动"))
            else:
                st.error(st.session_state.get("api_error") or "运行失败")
    with c3:
        st.caption("")
        if st.button("停止", use_container_width=True):
            result = api.stop_crawler(run_target)
            if result and result.get("accepted"):
                st.warning(result.get("message", "已请求停止"))
                st.rerun()
            elif result:
                st.info(result.get("message", "当前没有运行中的爬虫"))
            else:
                st.error(st.session_state.get("api_error") or "停止失败")
    with c4:
        st.caption("")
        if st.button("刷新记录", use_container_width=True):
            st.session_state.pop("api_cache", None)
            st.rerun()

    st.divider()
    st.subheader("最近采集记录")
    if st.button("清空记录", key="clear_crawl_logs"):
        if api.clear_crawl_logs():
            st.success("已清空")
            st.rerun()
        else:
            st.error(st.session_state.get("api_error") or "清空失败")
    logs = api.get_crawl_logs()
    if not logs:
        st.info(st.session_state.get("api_error") or "暂无记录")
        return

    for log in logs[:10]:
        status = {
            "running": "[运行中]",
            "success": "[成功]",
            "failed": "[失败]",
            "stopped": "[停止]",
        }.get(log.get("status"), "[未知]")
        started_at = log.get("started_at", "")
        with st.expander(
            f"{status} {log.get('source')} | {log.get('status')} | "
            f"发现 {log.get('items_found')} 新增 {log.get('items_new')} | "
            f"{started_at[5:16].replace('T', ' ')}"
        ):
            if log.get("error_message"):
                st.error(log["error_message"][:500])
