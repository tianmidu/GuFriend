"""
情报管理 — 前后端分离版
========================
情报审核和爬虫管理均通过后端 API。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st

from app.admin.api_client import api

EVENT_TYPES = ["new_release", "restock", "collab", "popup", "other"]


def show():
    st.title("情报管理")
    tab1, tab2 = st.tabs(["情报审核", "爬虫管理"])
    with tab1:
        _show_intel_tab()
    with tab2:
        _show_crawler_tab()


# ================= 情报审核 =================

def _show_intel_tab():
    st.caption("查看和管理情报，支持筛选和状态修改")

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        status_filter = st.selectbox("状态筛选",
            options=["published", "draft", "archived"],
            format_func=lambda x: {"published":"已发布","draft":"草稿","archived":"已归档"}.get(x, x),
            key="status_filter")
    with c2:
        event_filter = st.selectbox("事件类型",
            options=["全部"] + EVENT_TYPES,
            format_func=lambda x: {"全部":"全部","new_release":"新品","restock":"补货","collab":"联动","popup":"快闪","other":"其他"}.get(x, x),
            key="event_filter")
    with c3:
        st.caption("")
        st.button("刷新", key="refresh_intel", type="primary")

    items = api.get_intelligence(status_filter)
    if not items:
        st.info("暂无情报")
        return

    if event_filter != "全部":
        items = [i for i in items if i.get("event_type") == event_filter]

    st.subheader(f"共 {len(items)} 条")

    for item in items:
        icon = {"draft":"🟡","published":"🟢","archived":"⚫"}.get(item.get("status"), "")
        st.markdown(f"{icon} **{item.get('title', '')}**")
        parts = []
        if item.get("ip_name"): parts.append(f"IP: {item['ip_name']}")
        if item.get("character_name"): parts.append(f"角色: {item['character_name']}")
        if item.get("event_type"):
            parts.append({"new_release":"新品","restock":"补货","collab":"联动","popup":"快闪"}.get(item['event_type'], item['event_type']))
        if item.get("release_time"): parts.append(f"发售: {item['release_time'][:10]}")
        if item.get("ai_confidence"): parts.append(f"置信度: {item['ai_confidence']:.0%}")
        st.caption(" | ".join(parts))

        c1, c2 = st.columns([4, 1])
        with c2:
            if item.get("status") == "draft":
                if st.button("发布", key=f"pub_{item['id']}", type="primary"):
                    api.publish_intelligence(item["id"])
                    st.rerun()
            elif item.get("status") == "published":
                if st.button("归档", key=f"arch_{item['id']}"):
                    api.archive_intelligence(item["id"])
                    st.rerun()
        st.divider()


# ================= 爬虫管理 =================

def _show_crawler_tab():
    st.caption("管理各平台爬虫开关、间隔和手动运行")

    configs = api.get_crawlers()

    if not configs:
        st.info(st.session_state.get("api_error") or "暂无爬虫")
        return

    for cfg in configs:
        name = cfg["crawler_name"]
        c1, c2, c3, c4 = st.columns([1.5, 0.8, 0.8, 0.9])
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
            if new_int != cfg["interval_minutes"]:
                api.update_crawler(name, {"interval_minutes": new_int})
                st.rerun()
        with c3:
            st.caption("🟢 运行中" if cfg["is_enabled"] else "⚫ 已关闭")
        with c4:
            btn = "关闭" if cfg["is_enabled"] else "开启"
            if st.button(btn, key=f"toggle_{name}"):
                api.update_crawler(name, {"is_enabled": not cfg["is_enabled"]})
                st.rerun()
        st.divider()

    # 手动运行
    st.subheader("手动运行")
    c1, c2 = st.columns([2, 2])
    with c1:
        run_target = st.selectbox("选择爬虫", [c["crawler_name"] for c in configs], key="run_target")
    with c2:
        st.caption("")
        if st.button("立刻运行", type="primary", use_container_width=True):
            with st.spinner(f"运行 {run_target}..."):
                result = api.run_crawler(run_target)
                if result and result.get("saved_count", 0) > 0:
                    st.success(f"完成！新增 {result['saved_count']} 条情报")
                    st.json(result.get("preview", [])[:10])
                elif result:
                    st.warning("未获取到新情报")
                else:
                    st.error(st.session_state.get("api_error") or "运行失败")

    # 采集日志
    st.divider()
    st.subheader("最近采集记录")
    logs = api.get_crawl_logs()
    if not logs:
        st.info(st.session_state.get("api_error") or "暂无记录")
    else:
        for log in logs[:10]:
            icon = {"running":"🟡","success":"🟢","failed":"🔴"}.get(log.get("status"), "❓")
            started_at = log.get("started_at", "")
            with st.expander(
                f"{icon} {log.get('source')} | {log.get('status')} | "
                f"发现{log.get('items_found')} 新增{log.get('items_new')} | "
                f"{started_at[5:16].replace('T', ' ')}"
            ):
                if log.get("error_message"):
                    st.error(log["error_message"][:500])
