"""
帮抢管理 — 前后端分离版
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import streamlit as st
from app.admin.api_client import api


def show():
    st.title("帮抢管理")
    st.caption("查看和处理用户的帮抢请求")

    items = api.get_purchases()

    status_filter = st.selectbox("状态筛选",
        options=["全部","pending","accepted","processing","completed","failed","cancelled"],
        format_func=lambda x: {"全部":"全部","pending":"待处理","accepted":"已接单","processing":"处理中","completed":"已完成","failed":"失败","cancelled":"已取消"}.get(x,x))

    if status_filter != "全部":
        items = [i for i in items if i.get("status") == status_filter]

    if not items:
        st.info(st.session_state.get("api_error") or "暂无帮抢请求")
        return

    st.subheader(f"共 {len(items)} 条")
    flow = {"pending":[("accepted","接单")],"accepted":[("processing","处理中"),("cancelled","取消")],"processing":[("completed","完成"),("failed","失败")]}

    for req in items:
        icon = {"pending":"🟡","accepted":"🔵","processing":"🟠","completed":"🟢","failed":"🔴","cancelled":"⚫"}.get(req.get("status"),"❓")
        label = {"pending":"待处理","accepted":"已接单","processing":"处理中","completed":"已完成","failed":"失败","cancelled":"已取消"}.get(req.get("status"),req.get("status"))
        st.markdown(f"{icon} **{req.get('product_name','')}**")
        parts = [f"状态: {label}", f"数量: {req.get('quantity','')}"]
        if req.get("contact_info"): parts.append(f"联系: {req['contact_info']}")
        st.caption(" | ".join(parts))
        actions = flow.get(req.get("status"), [])
        if actions:
            cols = st.columns(len(actions))
            for idx, (ns, btn) in enumerate(actions):
                with cols[idx]:
                    if st.button(btn, key=f"pa_{req['id']}_{ns}"):
                        if api.update_purchase_status(req["id"], ns):
                            st.rerun()
                        else:
                            st.error(st.session_state.get("api_error") or "更新失败")
        st.divider()
