# 谷友（GuFriend）— 错误日志

> 记录开发过程中踩过的坑，下次开发前先看一遍。

---

## 1. UUID 类型：str vs uuid.UUID 混用

**现象**：`'str' object has no attribute 'hex'` 或 `StatementError`

**原因**：SQLAlchemy `Uuid` 列类型在做查询比较时，期望 `uuid.UUID` 对象而不是字符串。JWT 解码出来的 `user_id` 是字符串，直接传给 `User.id == user_id` 会报错。

**修复**：所有 UUID 查询前先 `uuid.UUID(str_value)` 转换。

```python
# 错误
result = await db.execute(select(User).where(User.id == user_id))

# 正确
uid = uuid.UUID(user_id)
result = await db.execute(select(User).where(User.id == uid))
```

**涉及文件**：`deps.py`, `user_service.py`, `intelligence_service.py`, `subscription_service.py`, `purchase_service.py`, `user_center.py`, `intelligence.py`（admin视图）

---

## 2. SQLite UUID 存储格式不一致

**现象**：UUID 比较总是 False，管理员检测失败

**原因**：SQLite 中 `Uuid` 列存储时把 `uuid.UUID` 对象存为无横线的紧凑格式（如 `d866da54395b4c55b3efb06eaf5679d0`），但 `str(uuid.UUID)` 返回的是有横线格式（如 `d866da54-395b-4c55-b3ef-b06eaf5679d0`）。直接用字符串比较会失败。

**修复**：两边都用 `uuid.UUID()` 包一层再比较。
```python
uid1 = uuid.UUID(str(val1))
uid2 = uuid.UUID(str(val2))
if uid1 == uid2:
    ...
```

---

## 3. Windows GBK 编码：中文乱码

**现象**：日志中文乱码、字典 key 为中文时查找失败

**原因**：Windows 控制台默认编码是 GBK，不是 UTF-8。Python 的 print/logging 输出中文时被 GBK 编码破坏。如果字典 key 是中文（如 `{"情报管理": True}`），在 Windows 上取值 `dict.get("情报管理")` 会失败因为 key 已损坏。

**修复**：
- 代码内部用英文 key，界面展示时才翻译成中文
- 不要在字典 key、变量名中使用中文
- 日志 emoji 也避免（Windows 控制台不支持）

---

## 4. Streamlit `pages/` 目录冲突

**现象**：左上角出现英文页面名，自定义侧边导航失效

**原因**：Streamlit 自动扫描入口脚本旁边的 `pages/` 目录，把里面的 `.py` 文件当作多页面导航。这与自定义侧边栏导航冲突。

**修复**：页面目录不要叫 `pages/`，改为 `views/` 或其他名字。

---

## 5. Streamlit 顶层 `asyncio.run()` 不可靠

**现象**：app.py 顶层的异步查询有时成功有时失败

**原因**：Streamlit 有自己的事件循环管理。在模块顶层（非 `show()` 函数内）调用 `asyncio.run()` 可能与 Streamlit 内部循环冲突。

**修复**：异步操作放在 `show()` 函数内部或放在 `st.session_state` 初始化时执行。不要把 `asyncio.run()` 放在 Streamlit 脚本的模块顶层。如果必须在顶层获取数据，用 `st.cache_data`。

**正确做法**：在登录流程中完成所有异步查询，把结果存入 `st.session_state`，其他页面只从 session state 读取。

---

## 6. passlib 与 bcrypt 5.x 不兼容

**现象**：`ValueError: password cannot be longer than 72 bytes`

**原因**：`passlib` 1.7.x 不支持 `bcrypt` >= 5.0。bcrypt 5.0 移除了 `__about__` 属性且拒绝 >72 字节的密码。

**修复**：安装 `bcrypt==4.0.1`（与 passlib 兼容的最高版本）。

```bash
pip install "bcrypt==4.0.1"
```

---

## 7. SQLite ALTER TABLE 不支持 NOT NULL

**现象**：`Cannot add a NOT NULL column with default value NULL`

**原因**：SQLite 不支持添加带 NOT NULL 且无默认值的新列。

**修复**：新增列时加 `server_default="0"`（布尔列）或 `server_default="''"`（字符串列）。

```python
can_manage_intelligence: Mapped[bool] = mapped_column(
    Boolean, default=False, server_default="0"
)
```

---

## 8. 模块导入时的阻塞 HTTP 调用

**现象**：`bilibili_sign.py` 在模块导入时发起同步 HTTP 请求获取 WBI 密钥

**原因**：`try: _get_cached_mixin_key()` 在模块底部执行，导入时就阻塞。虽然在 FastAPI 启动时不影响，但在异步上下文中导入会阻塞事件循环。

**修复**：改用懒加载——首次调用 `sign_params()` 时才获取和缓存 mixin_key。不要在模块顶层执行 IO 操作。

---

## 9. 缺少依赖声明

**现象**：`ModuleNotFoundError: No module named 'openai'` 或 `email_validator`

**原因**：`pyproject.toml` 中没有列出所有实际使用的包。

**修复**：每次新增第三方库后，同步更新 `pyproject.toml` 的 `dependencies` 列表。

当前完整依赖：
```
fastapi, uvicorn[standard], python-multipart,
sqlalchemy[asyncio], alembic, aiosqlite,
pydantic-settings, pydantic[email],
python-jose[cryptography], passlib[bcrypt]==1.7.4, bcrypt==4.0.1,
httpx, openai,
streamlit, pandas, beautifulsoup4, lxml,
scalar-fastapi
```

---

## 10. `__init__.py` 导出遗漏

**现象**：`from app.models import AdminRole` 报 ImportError

**原因**：`models/__init__.py` 中 import 了 `Admin` 但漏了 `AdminRole`，且 `__all__` 中却声明了。

**修复**：新增枚举/类时，检查 `__init__.py` 中的 import 和 `__all__` 是否同步更新。

---

## 11. Admin 创建时 `user_id=str(user.id)` 导致 UUID 错误

**现象**：创建管理员时报错 `'str' object has no attribute 'hex'`

**原因**：`Admin.user_id` 列虽然声明为 `Mapped[str]`，但外键引用了 `users.id`（Uuid 类型）。SQLAlchemy 的迁移自动推断该列为 Uuid 类型。传入字符串时，Uuid 处理器调用 `.hex` 报错。

**修复**：传入 `user.id`（UUID 对象本身），不要 `str()` 转换。
```python
# 错误
admin = Admin(user_id=str(user.id), ...)

# 正确
admin = Admin(user_id=user.id, ...)
```

---

## 12. Streamlit `st.session_state[key] = ""` 导致退出登录报错

**现象**：点「退出登录」后页面崩溃

**原因**：`st.session_state[key] = ""` 保留了 key 但将值设为空字符串。后续代码用 `if not st.session_state.user_id:` 判断时可能因 key 存在但值为空而产生意外行为。且 Streamlit 的 `st.sidebar.button` 在 rerun 后可能仍然返回 True，导致重复执行登出逻辑。

**修复**：用 `st.session_state.pop(key, None)` 彻底删除 key，并用 `.get()` 安全读取。
```python
# 错误
st.session_state[key] = ""
if not st.session_state.user_id:

# 正确
st.session_state.pop(key, None)
if not st.session_state.get("user_id"):
```

---

## 13. `st.session_state.user_id` 直接访问导致 KeyError

**现象**：退出登录后 `KeyError: 'user_id'`

**原因**：登出时删除了 user_id key，但其他代码直接访问 `st.session_state.user_id`（不用 `.get()`）。

**修复**：访问 session state 时一律用 `st.session_state.get("key", default)`，不用 `st.session_state.key`。
```python
# 错误
if not st.session_state.user_id:

# 正确
if not st.session_state.get("user_id"):
```

## 检查清单（开发前过一遍）

- [ ] UUID 参数是否都转换了 `uuid.UUID(str_val)`
- [ ] UUID 写入 ORM 时不要 `str()`，直接传 UUID 对象
- [ ] 字典 key 是否用的英文（Windows GBK 兼容）
- [ ] 日志/print 是否避免了中文和 emoji（Windows）
- [ ] 新增目录是否避开了 `pages/` 这个名字（Streamlit）
- [ ] `asyncio.run()` 是否没放在 Streamlit 模块顶层
- [ ] `st.session_state` 访问是否用了 `.get(key, default)` 而不是直接 `.key`
- [ ] 清除 session 是否用了 `.pop(key, None)` 而不是 `= ""`
- [ ] 新增列是否加了 `server_default`（SQLite）
- [ ] 新增依赖是否加到 `pyproject.toml`
- [ ] `__init__.py` 导出是否同步
- [ ] 模块顶层是否有 IO 操作（HTTP/文件）
- [ ] bcrypt 版本是否 4.0.1
- [ ] Playwright headless 在 Cloudflare 站点需用 `headless=False`
- [ ] f-string 写 JS 代码时，正则表达式需在 JS 字符串中正确转义（`\\\\d` 不是 `\\d`）
- [ ] 搜索关键词需 URL 编码：`quote_plus(keyword)` 把空格转 `+`
- [ ] `page.evaluate` 里的 JS 字符串包含 `/detail/` 等路径时需注意转义
- [ ] 前后端分离：Streamlit 视图通过 `api_client` 调 API，不直接操作数据库
- [ ] 爬虫管理嵌入情报管理页（第二个标签），不作为独立导航项
