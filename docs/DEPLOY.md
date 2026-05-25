# 谷友（GuFriend）— 部署指南

> 适合不熟悉 Python 的人按步骤操作。

---

## 一、环境要求

| 需要 | 版本 |
|------|------|
| Python | 3.11+ |
| 操作系统 | Windows / macOS / Linux |

不需要安装数据库 — 开发环境使用 SQLite（自动创建文件）。

---

## 二、安装步骤

### 第 1 步：下载项目

```bash
cd d:\GuFriend
```

### 第 2 步：创建虚拟环境

```bash
python -m venv .venv
```

如果有 conda 且网络通：
```bash
conda create -n GuFriend python=3.11 -y
conda activate GuFriend
```

### 第 3 步：安装依赖

```bash
.venv\Scripts\pip install fastapi "uvicorn[standard]" python-multipart "sqlalchemy[asyncio]>=2.0" alembic aiosqlite pydantic-settings "python-jose[cryptography]" "passlib[bcrypt]" httpx openai streamlit pandas beautifulsoup4 lxml
```

### 第 4 步：配置环境变量

复制 `.env.example` 为 `.env`：
```bash
copy .env.example .env
```

编辑 `.env`，填入你的 DeepSeek API Key：
```
AI_API_KEY=sk-你的真实key
```

> DeepSeek Key 免费注册获取：https://platform.deepseek.com/

### 第 5 步：初始化数据库

```bash
.venv\Scripts\alembic upgrade head
```

### 第 6 步：启动

打开**两个终端**：

**终端 1** — 后端 API：
```bash
.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```
验证：浏览器打开 http://localhost:8080/docs

**终端 2** — 用户界面：
```bash
.venv\Scripts\streamlit run app/admin/app.py
```
验证：浏览器打开 http://localhost:8501

---

## 三、常用命令

| 操作 | 命令 |
|------|------|
| 启动后端 | `.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8080` |
| 启动前端 | `.venv\Scripts\streamlit run app/admin/app.py` |
| 数据库迁移 | `.venv\Scripts\alembic upgrade head` |
| 生成新迁移 | `.venv\Scripts\alembic revision --autogenerate -m "描述"` |
| 测试爬虫 | `.venv\Scripts\python test_crawler.py` |
| 测试 AI | `.venv\Scripts\python test_ai_parser.py` |

---

## 四、切换数据库（可选）

`.env` 中修改一行即可：

```
# SQLite（开发）
DATABASE_URL=sqlite+aiosqlite:///./gufriend.db

# PostgreSQL（生产）
DATABASE_URL=postgresql+asyncpg://用户名:密码@localhost:5432/数据库名
```

---

## 五、默认管理员

| 用户名 | 密码 |
|--------|------|
| admin | admin123456 |

> 首次启动时自动创建。

---

## 六、常见问题

**Q: 启动报错 `ModuleNotFoundError`**
A: 依赖没装全，重新执行第 3 步。

**Q: `[B站签名] mixin_key 初始化完成` 是什么**
A: 正常提示，B站爬虫签名模块初始化。不影响使用。

**Q: AI 解析没反应**
A: 检查 `.env` 中 `AI_API_KEY` 是否填了真实的 DeepSeek Key。

**Q: 端口被占用**
A: 改 `.env` 中 `PORT=8080` 为其他端口（如 8000）。
