# 谷友项目框架与模块关系说明

> 读取日期：2026-05-25  
> 说明：本文按当前代码实现整理，不是产品宣传稿。它的目标是让你从“这个项目到底选了什么框架、每层干什么、模块之间怎么连”这几个问题入手，快速看懂整个项目。

---

## 1. 这个项目选的是什么框架

这个项目的主框架是：

| 位置 | 当前选型 | 作用 |
|------|----------|------|
| 后端 API | FastAPI | 对外提供 REST API、认证、业务入口、接口文档 |
| 管理/用户界面 | Streamlit | 提供可视化页面，方便用户和管理员操作 |
| ORM / 数据库访问 | SQLAlchemy 2.0 async | 用 Python 类操作数据库表 |
| 数据库迁移 | Alembic | 管理表结构变化 |
| 开发数据库 | SQLite + aiosqlite | 本地快速开发 |
| 生产数据库目标 | PostgreSQL + asyncpg | 生产环境推荐 |
| AI SDK | OpenAI SDK 兼容 DeepSeek | 调 DeepSeek，把爬虫原始文本解析成结构化情报 |
| 爬虫 | httpx + Playwright | httpx 抓 API，Playwright 抓 AmiAmi 这类有浏览器校验的网站 |
| 推送 | FCM 适配器 | 未来接 Firebase Cloud Messaging，当前主要是记录和模拟 |
| API 文档 | Scalar | 替代 Swagger/ReDoc，入口是 `/api-docs` |

一句话总结：

> 谷友是一个 Python 技术栈的“模块化单体”：FastAPI 做后端核心，Streamlit 做界面，SQLAlchemy 管数据库，爬虫和 AI 作为独立业务模块挂在同一个应用里。

它不是传统的“Vue/React 前端 + 后端 API”项目。当前界面层用的是 Streamlit，所以开发速度快，适合管理后台、原型验证、内部工具和早期产品。

---

## 2. 总体架构

项目可以理解成三条主线：

```text
用户操作线：
Streamlit 页面 -> FastAPI API -> services -> models -> database

情报采集线：
scheduler / 手动按钮 -> crawler -> ai/parser -> intelligence_service -> database

通知推送线：
情报发布 -> matching_service -> notification_service -> push_notifications -> push/FCM
```

整体结构：

```text
app/
├── main.py             # FastAPI 应用入口
├── core/               # 基础设施：配置、数据库、安全、异常
├── models/             # ORM 数据库模型
├── schemas/            # Pydantic 请求/响应模型
├── api/v1/             # FastAPI 路由层
├── services/           # 业务逻辑层
├── crawler/            # 爬虫模块
├── ai/                 # AI 解析模块
├── push/               # 推送模块
├── scheduler/          # 后台定时任务
├── admin/              # Streamlit 界面
└── utils/              # 日志等工具
```

推荐理解方式：

```text
api/v1      = 门面，负责接请求和返回响应
schemas     = 合同，规定请求/响应长什么样
services    = 大脑，放核心业务规则
models      = 数据结构，映射数据库表
core        = 地基，提供配置、连接、安全能力
crawler     = 外部信息入口
ai          = 原始信息到结构化信息的转换器
push        = 通知发送出口
admin       = 人操作系统的界面
scheduler   = 自动触发后台任务的时钟
```

---

## 3. 启动与运行关系

### 3.1 后端启动

FastAPI 入口在 `app/main.py`：

```bash
.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

启动时做这些事：

1. 创建 FastAPI 应用。
2. 注册 CORS 中间件。
3. 注册全局业务异常处理器。
4. 注册 API 路由：
   - `/api/v1/system`
   - `/api/v1/auth`
   - `/api/v1/users`
   - `/api/v1/intelligence`
   - `/api/v1/subscriptions`
   - `/api/v1/notifications`
   - `/api/v1/purchase`
5. 在开发环境自动建表。
6. 创建默认超级管理员 `admin / admin123456`。
7. 启动后台爬虫调度器。

API 文档入口：

```text
http://localhost:8080/api-docs
```

### 3.2 Streamlit 界面启动

Streamlit 入口在 `app/admin/app.py`：

```bash
.venv\Scripts\streamlit run app/admin/app.py
```

界面入口：

```text
http://localhost:8501
```

Streamlit 根据 `st.session_state.admin_perms` 判断显示哪些页面：

| 页面 | 文件 | 作用 |
|------|------|------|
| 用户中心 | `app/admin/views/user_center.py` | 登录、注册、看情报、订阅、通知、帮抢 |
| 情报管理 | `app/admin/views/intelligence.py` | 情报审核、爬虫开关、手动运行 |
| 帮抢管理 | `app/admin/views/purchase.py` | 管理帮抢订单 |
| 推送管理 | `app/admin/views/push_mgmt.py` | 推送相关页面 |
| 管理员管理 | `app/admin/views/admin_mgmt.py` | 创建/删除管理员、分配权限 |
| 用户管理 | `app/admin/views/user_mgmt.py` | 查看普通用户 |

---

## 4. 分层说明

## 4.1 core：基础设施层

位置：`app/core/`

| 文件 | 作用 |
|------|------|
| `config.py` | 用 `pydantic-settings` 从 `.env` 读取配置 |
| `database.py` | 创建 SQLAlchemy async engine、session、Base |
| `security.py` | 密码哈希、密码校验、JWT 创建和解析 |
| `exceptions.py` | 业务异常类，比如未授权、未找到、冲突 |

这一层是地基，其他模块可以依赖它。

关键点：

- `settings` 是全局配置单例。
- `DATABASE_URL` 控制 SQLite/PostgreSQL 切换。
- `get_db()` 是 FastAPI 依赖注入用的数据库会话。
- `async_session_factory` 给非 API 场景使用，比如定时任务、Streamlit 本地 DB 操作。

---

## 4.2 models：数据库模型层

位置：`app/models/`

这一层定义数据库表结构，使用 SQLAlchemy ORM。

当前主要表：

| 表 | 模型 | 作用 |
|----|------|------|
| `users` | `User` | 用户账号、邮箱、密码哈希、启用状态 |
| `admins` | `Admin` | 管理员角色和权限 |
| `subscriptions` | `Subscription` | 用户订阅的 IP、角色、店铺、关键词 |
| `intelligence_items` | `IntelligenceItem` | 情报核心表 |
| `user_devices` | `UserDevice` | 用户设备和 FCM token |
| `push_notifications` | `PushNotification` | 推送记录 |
| `purchase_requests` | `PurchaseRequest` | 帮抢登记 |
| `crawler_configs` | `CrawlerConfig` | 爬虫开关和采集间隔 |
| `crawl_logs` | `CrawlLog` | 每次爬虫运行日志 |

核心关系：

```text
User 1 -> N Subscription
User 1 -> N UserDevice
User 1 -> N PushNotification
User 1 -> N PurchaseRequest
User 1 -> 1 Admin

IntelligenceItem 1 -> N PushNotification
IntelligenceItem 1 -> N PurchaseRequest
```

情报状态流：

```text
draft -> published -> archived
```

帮抢状态流：

```text
pending -> accepted -> processing -> completed
                               └-> failed / cancelled
```

通知状态流：

```text
pending -> sent -> delivered -> read
             └-> failed
```

---

## 4.3 schemas：接口数据格式层

位置：`app/schemas/`

这一层用 Pydantic 定义 API 的请求和响应格式。

| 文件 | 对应模块 |
|------|----------|
| `auth.py` | 注册、登录、Token 响应 |
| `user.py` | 用户信息响应、用户更新 |
| `intelligence.py` | 情报列表、详情、更新 |
| `subscription.py` | 订阅创建、更新、响应 |
| `notification.py` | 通知响应 |
| `purchase.py` | 帮抢创建、更新、响应 |

它的作用是隔离数据库模型和外部 API：

```text
数据库对象 IntelligenceItem
        -> IntelligenceResponse.model_validate(item)
        -> JSON 响应给前端/Streamlit
```

好处：

- API 返回字段可控。
- 不把 ORM 对象直接暴露给外部。
- 请求参数能自动校验。

---

## 4.4 api/v1：接口路由层

位置：`app/api/v1/`

这一层负责接 HTTP 请求，不应该写太多业务逻辑。它主要做：

1. 接收请求参数。
2. 通过 `Depends(get_db)` 拿数据库会话。
3. 通过 `Depends(get_current_user)` 拿当前登录用户。
4. 调 service。
5. 把结果转成 schema 返回。

当前接口数量：18 个。

| 模块 | 文件 | 路径前缀 | 说明 |
|------|------|----------|------|
| 系统 | `system.py` | `/api/v1/system` | 健康检查 |
| 认证 | `auth.py` | `/api/v1/auth` | 注册、登录、刷新 Token |
| 用户 | `users.py` | `/api/v1/users` | 当前用户信息 |
| 情报 | `intelligence.py` | `/api/v1/intelligence` | 情报列表、详情、修改 |
| 订阅 | `subscriptions.py` | `/api/v1/subscriptions` | 订阅 CRUD |
| 通知 | `notifications.py` | `/api/v1/notifications` | 我的通知、标记已读 |
| 帮抢 | `purchase.py` | `/api/v1/purchase` | 提交、查询、修改帮抢 |

认证依赖在 `app/api/deps.py`：

```text
Authorization: Bearer <token>
        -> decode_access_token()
        -> 根据 sub 查 users 表
        -> 返回当前 User
```

注意：当前 `PATCH /api/v1/intelligence/{id}` 和 `PATCH /api/v1/purchase/{id}` 的代码注释里提到管理员权限后续加入，实际接口层还没有完整管理员权限校验。

---

## 4.5 services：业务逻辑层

位置：`app/services/`

这一层是项目的核心业务规则。

| 文件 | 作用 |
|------|------|
| `user_service.py` | 注册、登录、更新用户、创建默认管理员 |
| `subscription_service.py` | 创建/查询/启停/删除订阅 |
| `intelligence_service.py` | AI 解析后入库、情报查询、情报状态更新 |
| `matching_service.py` | 情报和用户订阅匹配 |
| `notification_service.py` | 为匹配用户创建通知记录 |
| `purchase_service.py` | 用户提交帮抢、管理员处理帮抢 |

典型调用链：

```text
api/v1/subscriptions.py
  -> subscription_service.create_subscription()
    -> models.Subscription
    -> db.flush()
```

情报发布的关键链路：

```text
intelligence_service.update_intelligence_status(..., PUBLISHED)
  -> matching_service.find_matched_users()
  -> notification_service.create_notifications_for_intelligence()
  -> push_notifications 表新增 pending 通知
```

需要注意的当前实现细节：

- `parse_and_save_batch()` 会把新情报存为 `draft`。
- 当前后台定时任务也是存草稿，等待管理员审核。
- `update_intelligence()` 只是直接 set 字段；如果通过 API 把 status 改成 `published`，当前不会调用 `update_intelligence_status()`，因此不会触发匹配通知。这个点后续可以统一修正。

---

## 5. 独立业务模块

## 5.1 crawler：爬虫模块

位置：`app/crawler/`

设计方式：策略模式。

```text
BaseCrawler
  -> AmiamiCrawler
  -> BilibiliCrawler
  -> WeiboCrawler
  -> DemoCrawler
```

统一数据结构是 `RawItem`：

```text
platform
source_url
title
content
images
author
published_at
```

`CrawlerManager` 负责：

- 注册爬虫。
- 检查爬虫是否启用。
- 运行单个或全部爬虫。
- 失败时创建管理员告警通知。
- 写入采集日志。

当前实际注册：

```text
amiami
```

`weibo` 和 `bilibili` 有实现文件，但在 `manager.py` 里没有注册，所以默认不会跑。

AmiAmi 爬虫特点：

- 使用 Playwright 打开真实 Chromium。
- `headless_mode=False`，因为 AmiAmi/Cloudflare 对无头浏览器更敏感。
- 关键词搜索后进入详情页。
- 从详情页提取标题、价格、发售日期、图片、状态。
- 最后按 `source_url` 去重。

---

## 5.2 ai：AI 解析模块

位置：`app/ai/`

核心文件：

| 文件 | 作用 |
|------|------|
| `parser.py` | 调 DeepSeek/OpenAI 兼容接口，解析情报 |
| `prompts.py` | System Prompt 和 User Prompt 模板 |

输入：

```text
RawItem(title/content/source_url/images/author)
```

输出：

```text
ParsedIntelligence(
  title,
  ip_name,
  character_name,
  shop_name,
  product_type,
  event_type,
  release_time,
  confidence,
  platform,
  source_url,
  images
)
```

AI 解析后的数据进入 `intelligence_service._save_one()`，再保存为 `IntelligenceItem`。

容错策略：

- 单条解析失败不会中断整批。
- 失败的数据会以 `confidence=0.0` 返回。
- `confidence < 0.3` 的数据不会入库。

---

## 5.3 scheduler：定时任务模块

位置：`app/scheduler/tasks.py`

它在 `app/main.py` 的 lifespan 中启动：

```text
FastAPI 启动 -> start_scheduler() -> 后台 _crawl_loop()
```

工作方式：

1. 每 30 秒扫描一次已注册爬虫。
2. 读取 `crawler_configs` 判断是否启用。
3. 根据最近一条 `crawl_logs.started_at` 判断是否到采集间隔。
4. 到时间就运行爬虫。
5. 调 `parse_and_save_batch()` 解析并保存。
6. 提交数据库事务。

当前定时任务会把情报保存为草稿，日志里也写了“等待管理员审核”。

---

## 5.4 push：推送模块

位置：`app/push/`

| 文件 | 作用 |
|------|------|
| `manager.py` | 扫描 pending 通知并发送 |
| `fcm.py` | FCM 发送适配器 |

当前流程：

```text
push_pending_notifications()
  -> 查询 push_notifications where status=pending
  -> 查询用户活跃设备 user_devices
  -> fcm_adapter.send()
  -> 更新 sent / failed
```

当前 `firebase-admin` 不是主依赖，FCM 凭证也可能没有配置，所以推送适配器更多是“接口框架 + 模拟日志”。这适合后续接真实移动端或 Web Push。

---

## 5.5 admin：Streamlit 界面模块

位置：`app/admin/`

Streamlit 是当前前端/后台界面。它不是传统前端工程，但能快速搭出可操作页面。

主要结构：

```text
app/admin/app.py
  -> 根据权限显示页面
  -> app/admin/views/*.py
```

API 客户端：

```text
app/admin/api_client.py
```

它封装了：

- 登录/注册。
- 自动保存 token 到 `st.session_state`。
- 带 `Authorization` 请求后端 API。
- 获取情报、订阅、通知、帮抢等数据。

当前实际状态：

- 用户中心、情报列表、订阅、通知、帮抢等主要流程通过 API。
- 管理员管理、用户管理、爬虫配置、部分权限判断仍直接使用 `async_session_factory` 访问数据库。

也就是说，项目目标是：

```text
admin -> api -> services -> models
```

但当前还存在一部分：

```text
admin -> database / services
```

这在早期开发可以接受，但后续如果要做权限、审计和多端一致性，建议逐步把这些本地 DB 操作迁移为正式 API。

---

## 6. 核心业务流程

## 6.1 用户注册/登录

```text
Streamlit 登录/注册
  -> api_client.py
  -> POST /api/v1/auth/login 或 /register
  -> user_service
  -> users 表
  -> 返回 JWT
  -> Streamlit 存入 st.session_state.token
```

密码不会明文保存，`security.py` 使用哈希。

---

## 6.2 用户订阅

```text
用户新增订阅
  -> POST /api/v1/subscriptions/
  -> get_current_user()
  -> subscription_service.create_subscription()
  -> subscriptions 表
```

支持订阅类型：

| 类型 | 含义 |
|------|------|
| `ip` | 按作品/IP 订阅 |
| `character` | 按角色订阅 |
| `shop` | 按店铺订阅 |
| `keyword` | 按关键词订阅 |

匹配规则是 OR：只要一个维度命中，就认为用户匹配到这条情报。

---

## 6.3 爬虫到情报入库

```text
定时任务或手动按钮
  -> crawler_manager.run_one("amiami")
  -> AmiamiCrawler.fetch()
  -> List[RawItem]
  -> intelligence_service.parse_and_save_batch()
  -> AIParser.parse_batch()
  -> List[ParsedIntelligence]
  -> 去重 source_url
  -> confidence >= 0.3 才入库
  -> intelligence_items.status = draft
```

当前默认是“先入草稿，再人工审核发布”。

---

## 6.4 情报审核发布

```text
管理员在 Streamlit 情报管理页点击发布
  -> api.publish_intelligence()
  -> PATCH /api/v1/intelligence/{id}
  -> intelligence_service.update_intelligence()
  -> status = published
```

注意：当前 API 路径只是更新字段，没有走 `update_intelligence_status()`，所以不会自动触发订阅匹配和通知创建。这是当前代码里最值得后续统一的一个点。

理想流程应该是：

```text
发布情报
  -> update_intelligence_status(PUBLISHED)
  -> find_matched_users()
  -> create_notifications_for_intelligence()
```

---

## 6.5 情报匹配和通知

匹配发生在 `matching_service.find_matched_users()`。

匹配字段：

```text
intelligence.ip_name         -> subscription.sub_type = ip
intelligence.character_name  -> subscription.sub_type = character
intelligence.shop_name       -> subscription.sub_type = shop
title/description 包含关键词 -> subscription.sub_type = keyword
```

匹配到用户后：

```text
notification_service.create_notifications_for_intelligence()
  -> push_notifications 表新增 pending 通知
```

真正发送需要调用：

```text
push.manager.push_pending_notifications()
```

当前代码里没有看到它被定时任务自动调用，所以推送发送也属于后续可以补齐的调度点。

---

## 6.6 帮抢流程

```text
用户提交帮抢
  -> POST /api/v1/purchase/
  -> purchase_service.create_request()
  -> purchase_requests 表 status=pending

管理员更新状态
  -> PATCH /api/v1/purchase/{id}
  -> purchase_service.update_request_status()
  -> status 改为 accepted/processing/completed/failed/cancelled
```

帮抢可以关联情报，也可以是不关联情报的普通商品请求。

---

## 7. 模块依赖关系

推荐依赖方向：

```text
Streamlit admin
    -> FastAPI api
        -> services
            -> models
                -> core.database

crawler
    -> ai
    -> services

scheduler
    -> crawler
    -> services

services
    -> push
```

当前实际存在的额外依赖：

```text
admin/views/*
    -> async_session_factory
    -> models
    -> services
```

这不一定是错误，但它会带来几个影响：

- 管理员权限逻辑分散在界面和后端。
- 后续如果做 App、小程序、Web 前端，这些直接 DB 操作不能复用。
- 审计、日志、接口权限会更难统一。

后续演进方向：

```text
把 admin 里的直接数据库操作逐步迁移到 api/v1/admin 或 api/v1/crawler
```

---

## 8. 现在的架构优点

1. 技术栈轻，启动快，适合个人项目和早期 MVP。
2. FastAPI + Pydantic + SQLAlchemy 的分层比较清楚。
3. 爬虫、AI、推送都被拆成独立模块，后续扩展平台比较方便。
4. SQLite 开发方便，生产也预留了 PostgreSQL。
5. Streamlit 能很快做出可操作后台，不需要先搭复杂前端工程。
6. 文档目录比较完整，已经有系统设计、数据流、部署、数据库等材料。

---

## 9. 当前需要注意的架构缝隙

这些不是“项目不能用”，而是后续继续做大时最好收口的点。

| 问题 | 当前表现 | 建议 |
|------|----------|------|
| 管理员权限校验不完整 | 部分接口注释写了 P3 加入，代码里还没统一校验 | 增加 `get_current_admin` / 权限依赖 |
| 情报发布触发链路不统一 | API 更新 status 不会触发匹配通知 | API 发布时调用 `update_intelligence_status()` |
| Streamlit 仍直连数据库 | 管理员/用户/爬虫配置页面有本地 DB 操作 | 新增管理 API，逐步迁移 |
| 推送发送未纳入调度 | 有 `push_pending_notifications()`，但没看到定时调用 | 在 scheduler 增加 pending 通知发送循环 |
| 已实现爬虫未全部注册 | `weibo`、`bilibili` 有实现但默认未注册 | 根据可用性决定是否注册，并在后台展示 |
| 文档和代码局部不一致 | 旧数据流文档提到自动发布，当前代码是草稿审核 | 以当前代码为准，更新旧文档 |
| 依赖声明不完整 | 代码使用 `streamlit`、`scalar_fastapi`、`playwright`、可选 `firebase_admin`，但 `pyproject.toml` 没有全部声明 | 把运行必需依赖补进 `pyproject.toml`，可选推送依赖放到 extra |

---

## 10. 新人阅读顺序

如果你要重新理解这个项目，建议按这个顺序看：

1. `app/main.py`：看项目怎么启动、注册哪些路由。
2. `app/core/config.py` 和 `app/core/database.py`：看配置和数据库怎么来。
3. `app/models/*.py`：看业务数据有哪些表。
4. `app/api/v1/*.py`：看外部 API 能做什么。
5. `app/services/*.py`：看真正业务逻辑。
6. `app/admin/app.py` 和 `app/admin/api_client.py`：看界面怎么调后端。
7. `app/admin/views/user_center.py`：看普通用户完整操作路径。
8. `app/admin/views/intelligence.py`：看情报审核和爬虫管理。
9. `app/crawler/manager.py` 和 `app/crawler/amiami.py`：看爬虫怎么跑。
10. `app/ai/parser.py`：看 AI 怎么把原始数据转成情报。
11. `app/scheduler/tasks.py`：看自动任务怎么触发。

---

## 11. 一句话架构判断

如果要给当前项目定性：

> 这是一个以 FastAPI 为核心、Streamlit 为界面、爬虫 + AI 解析为数据入口的模块化单体项目。它的分层方向是正确的，适合继续迭代；下一步最值得做的是把管理员权限、情报发布通知、推送调度和 Streamlit 直连数据库这几个点收口。
