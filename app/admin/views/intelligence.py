"""
情报管理 — 前后端分离版
========================
情报审核通过 API 查询，爬虫管理保留本地访问。
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import streamlit as st
from sqlalchemy import select

from app.admin.api_client import api
from app.core.database import async_session_factory
from app.models.crawl_log import CrawlLog
from app.models.crawler_config import CrawlerConfig
from app.models.intelligence import IntelEventType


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
            options=["全部"] + [e.value for e in IntelEventType],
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


# ================= 爬虫管理（保留本地DB访问） =================

def _show_crawler_tab():
    st.caption("管理各平台爬虫开关、间隔和手动运行")

    asyncio.run(_ensure_configs())
    configs = asyncio.run(_fetch_configs())

    if not configs:
        st.info("暂无爬虫")
        return

    for cfg in configs:
        c1, c2, c3, c4 = st.columns([1.5, 0.8, 0.8, 0.9])
        with c1:
            st.write(f"**{cfg.crawler_name}**")
        with c2:
            new_int = st.number_input("间隔(分)", value=cfg.interval_minutes, min_value=1, max_value=1440,
                                      key=f"interval_{cfg.crawler_name}")
            if new_int != cfg.interval_minutes:
                asyncio.run(_set_interval(cfg.crawler_name, new_int))
                st.rerun()
        with c3:
            st.caption("🟢 运行中" if cfg.is_enabled else "⚫ 已关闭")
        with c4:
            btn = "关闭" if cfg.is_enabled else "开启"
            if st.button(btn, key=f"toggle_{cfg.crawler_name}"):
                asyncio.run(_toggle_crawler(cfg.crawler_name, not cfg.is_enabled))
                st.rerun()
        st.divider()

    # 手动运行
    st.subheader("手动运行")
    c1, c2 = st.columns([2, 2])
    with c1:
        run_target = st.selectbox("选择爬虫", [c.crawler_name for c in configs], key="run_target")
    with c2:
        st.caption("")
        if st.button("立刻运行", type="primary", use_container_width=True):
            with st.spinner(f"运行 {run_target}..."):
                try:
                    count, preview = asyncio.run(_run_crawler_now(run_target))
                    if count > 0:
                        st.success(f"完成！新增 {count} 条情报")
                        st.json(preview[:10])
                    else:
                        st.warning("未获取到新情报")
                except Exception as e:
                    st.error(f"失败：{e}")

    # 采集日志
    st.divider()
    st.subheader("最近采集记录")
    logs = asyncio.run(_fetch_logs())
    if not logs:
        st.info("暂无记录")
    else:
        for log in logs[:10]:
            icon = {"running":"🟡","success":"🟢","failed":"🔴"}.get(log.status, "❓")
            with st.expander(
                f"{icon} {log.source} | {log.status} | "
                f"发现{log.items_found} 新增{log.items_new} | "
                f"{log.started_at.strftime('%m/%d %H:%M')}"
            ):
                if log.error_message:
                    st.error(log.error_message[:500])


# ================= 本地 DB 函数（爬虫管理专用） =================

async def _ensure_configs():
    from app.crawler.manager import crawler_manager as cm
    platforms = cm.list_platforms()
    async with async_session_factory() as db:
        for name in platforms:
            r = await db.execute(select(CrawlerConfig).where(CrawlerConfig.crawler_name == name))
            if not r.scalar_one_or_none():
                db.add(CrawlerConfig(crawler_name=name, is_enabled=True, interval_minutes=30))
        await db.commit()

async def _fetch_configs() -> list:
    async with async_session_factory() as db:
        return list((await db.execute(select(CrawlerConfig))).scalars().all())

async def _toggle_crawler(name: str, enabled: bool):
    async with async_session_factory() as db:
        r = await db.execute(select(CrawlerConfig).where(CrawlerConfig.crawler_name == name))
        cfg = r.scalar_one_or_none()
        if cfg: cfg.is_enabled = enabled; await db.commit()

async def _set_interval(name: str, minutes: int):
    async with async_session_factory() as db:
        r = await db.execute(select(CrawlerConfig).where(CrawlerConfig.crawler_name == name))
        cfg = r.scalar_one_or_none()
        if cfg: cfg.interval_minutes = minutes; await db.commit()

async def _run_crawler_now(name: str) -> tuple:
    from app.crawler.manager import crawler_manager as cm
    from app.services.intelligence_service import parse_and_save_batch
    from app.services.intelligence_service import update_intelligence_status
    from app.models.intelligence import IntelStatus

    async with async_session_factory() as db:
        raw = await cm.run_one(name, db)
        if not raw: return 0, []
        saved = await parse_and_save_batch(db, raw)
        await db.commit()
        preview = []
        for item in saved:
            try:
                await update_intelligence_status(db, str(item.id), IntelStatus.PUBLISHED)
                preview.append({"title": item.title[:50], "ip": item.ip_name or "", "confidence": item.ai_confidence})
            except Exception: pass
        await db.commit()
        return len(saved), preview

async def _fetch_logs() -> list:
    async with async_session_factory() as db:
        return list((await db.execute(
            select(CrawlLog).order_by(CrawlLog.started_at.desc()).limit(20)
        )).scalars().all())
