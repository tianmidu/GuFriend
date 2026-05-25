# 08 — Streamlit 界面

## 入口

```bash
.venv\Scripts\streamlit run app/admin/app.py
```

## app.py 怎么工作的

```
st.session_state.admin_perms  ← 登录时设置
    ↓
根据权限构建导航菜单
    ↓
st.sidebar.radio 显示导航
    ↓
点哪个加载哪个 show()
```

**每交互一次完整重跑 app.py。状态靠 st.session_state 记忆。**

## 页面清单

| 页面 | 文件 | 谁可见 |
|------|------|--------|
| 🏠 用户中心 | views/user_center.py | 所有人 |
| 📋 情报管理 | views/intelligence.py | intel 权限 |
| 📦 帮抢管理 | views/purchase.py | purchase 权限 |
| 📲 推送管理 | views/push_mgmt.py | push 权限 |
| 👥 管理员管理 | views/admin_mgmt.py | admin 权限 |
| 👤 用户管理 | views/user_mgmt.py | admin 权限 |

## 用户中心标签（登录后）

| 普通用户 | 管理员 |
|---------|--------|
| 💬 社区 | 📋 情报浏览 |
| 🔔 我的订阅 | 🔔 我的订阅 |
| 📬 我的通知 | 📬 我的通知 |
| 🙏 我的帮抢 | 🙏 我的帮抢 |

## 权限导航构建

```python
perms = st.session_state.get("admin_perms", {})

nav = ["🏠 用户中心"]
if perms.get("intel"):    nav.append("📋 情报管理")
if perms.get("purchase"): nav.append("📦 帮抢管理")
if perms.get("push"):     nav.append("📲 推送管理")
if perms.get("admin"):    nav.append("👥 管理员管理")
if perms.get("admin"):    nav.append("👤 用户管理")
```

## 怎么加一个新页面

1. `app/admin/views/xxx.py` → 必须有 `def show():`
2. `app/admin/app.py` → 加导航项 + 路由分支
3. 如需权限 → `if perms.get("xxx"): nav.append(...)`

## 注意事项

- 目录名是 `views/` 不是 `pages/`（Streamlit 自动扫描冲突的坑）
- session_state 访问用 `.get(key, default)` 不要直接 `.key`
- 清除用 `.pop(key, None)` 不要 `= ""`
- asyncio.run() 不要放模块顶层（Streamlit 事件循环冲突）
- 字典 key 用英文（Windows GBK 兼容）

---

## 补充记录

（后续新增内容在此追加）
