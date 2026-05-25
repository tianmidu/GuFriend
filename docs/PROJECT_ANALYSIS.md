# 谷友（GuFriend）— 第一阶段：项目分析

> **文档类型**：项目分析报告（Phase 1）
> **创建日期**：2026-05-19
> **项目阶段**：MVP 启动前分析
> **目标读者**：项目负责人（研究生）+ AI 协作者（Claude）

---

## 目录

1. [项目理解](#一项目理解)
2. [核心业务流程](#二核心业务流程)
3. [系统架构设计](#三系统架构设计)
4. [模块划分](#四模块划分)
5. [数据库设计](#五数据库设计)
6. [开发顺序与里程碑](#六开发顺序与里程碑)
7. [MVP 范围边界](#七mvp-范围边界)
8. [风险点与应对策略](#八风险点与应对策略)
9. [时间规划](#九时间规划)
10. [后续扩展预留](#十后续扩展预留)

---

## 一、项目理解

### 1.1 项目定位

谷友是一个 **面向二次元谷圈用户的情报订阅与帮抢平台**。

**核心问题**：谷圈用户（买谷人）需要天天蹲微博、刷淘宝、看B站动态，才能不错过限定发售和补货。这个过程中存在：

- **信息分散** — 情报散落在微博、淘宝、B站、官方商城等多个平台
- **时效压力** — 限定商品往往在几分钟内售罄
- **人工成本高** — 用户需要持续关注多个信息源，耗费大量精力

**谷友的解决方案**：自动采集 + AI解析 + 订阅匹配 + Push通知 + 帮抢登记。

### 1.2 用户画像

| 角色 | 需求 | 痛点 |
|------|------|------|
| 普通用户（买谷人） | 及时收到关注IP的发售/补货通知 | 不想天天蹲微博 |
| 帮抢者 | 快速接收帮抢请求，高效处理 | 信息分散，沟通成本高 |
| 管理员（运营） | 管理情报质量、处理帮抢订单 | 需要人工审核和干预入口 |

### 1.3 核心价值主张

> **让用户不错过发售、不错过补货、不需要天天蹲微博。**

---

## 二、核心业务流程

### 2.1 整体业务闭环

```mermaid
flowchart LR
    A[🎯 自动采集<br/>微博/淘宝/B站/官店] --> B[🤖 AI解析<br/>提取IP/角色/时间/类型]
    B --> C[📋 情报入库<br/>结构化存储]
    C --> D[🔔 订阅匹配<br/>用户订阅 ∩ 新情报]
    D --> E[📲 Push通知<br/>FCM推送]
    E --> F[👤 用户查看<br/>情报流浏览]
    F --> G[🙏 帮抢登记<br/>提交帮我抢]
    G --> H[🛠️ 管理后台<br/>订单处理]
```

### 2.2 详细数据流

```mermaid
flowchart TB
    subgraph 自动采集层
        A1[微博爬虫]
        A2[淘宝爬虫]
        A3[B站爬虫]
        A4[官网爬虫]
    end

    subgraph AI解析层
        B1[文本提取]
        B2[实体识别]
        B3[事件分类]
        B4[时间提取]
    end

    subgraph 业务处理层
        C1[情报Service]
        C2[订阅Service]
        C3[匹配引擎]
        C4[Push Service]
    end

    subgraph 用户交互层
        D1[情报流API]
        D2[订阅API]
        D3[帮抢API]
        D4[用户API]
    end

    subgraph 展示层
        E1[Flutter App]
        E2[Streamlit后台]
    end

    A1 & A2 & A3 & A4 -->|原始数据| B1
    B1 --> B2 & B3 & B4
    B2 & B3 & B4 -->|结构化情报| C1
    C1 --> C3
    C2 --> C3
    C3 -->|匹配结果| C4
    C4 -->|FCM| E1
    D1 & D2 & D3 & D4 --> C1 & C2
    E1 --> D1 & D2 & D3 & D4
    E2 --> D1 & D2 & D3 & D4
```

### 2.3 关键业务规则

| 规则 | 说明 |
|------|------|
| 采集频率 | 每个平台根据重要度设定不同频率（微博15分钟，淘宝30分钟，B站1小时） |
| 去重策略 | 同一URL + 同一标题 → 视为重复，不入库 |
| AI解析 | 所有爬取内容必须经过AI提取结构化信息，未解析成功的标记为草稿 |
| 匹配规则 | 用户订阅的IP/角色/店铺/关键词 与 情报中的对应字段做匹配（OR逻辑） |
| Push限频 | 同一用户同一小时内最多收到3条Push，防止骚扰 |
| 帮抢流转 | pending → accepted → processing → completed/failed，由管理员手动推进 |

---

## 三、系统架构设计

### 3.1 整体架构图

```mermaid
graph TB
    subgraph 前端层
        FE1[Flutter App<br/>用户端]
        FE2[Streamlit<br/>管理后台]
    end

    subgraph API网关层
        GW[FastAPI<br/>RESTful API]
    end

    subgraph 业务服务层
        S1[用户Service]
        S2[情报Service]
        S3[订阅Service]
        S4[匹配Service]
        S5[Push Service]
        S6[帮抢Service]
    end

    subgraph 自动化层
        CR1[Crawler Manager]
        CR2[Weibo Crawler]
        CR3[Taobao Crawler]
        CR4[Bilibili Crawler]
        AI[AI Parser]
    end

    subgraph 任务调度层
        SCH[APScheduler]
    end

    subgraph 数据层
        DB[(PostgreSQL<br/>主数据库)]
        CACHE[(Redis<br/>缓存层)]
    end

    subgraph 外部服务
        EXT1[OpenAI API]
        EXT2[Firebase Cloud Messaging]
    end

    FE1 --> GW
    FE2 --> GW
    GW --> S1 & S2 & S3 & S4 & S5 & S6
    S1 & S2 & S3 & S4 & S5 & S6 --> DB
    S4 --> CACHE
    SCH --> CR1
    CR1 --> CR2 & CR3 & CR4
    CR2 & CR3 & CR4 -->|原始数据| AI
    AI -->|结构化| S2
    S5 --> EXT2
    AI --> EXT1
```

### 3.2 架构设计原则

| 原则 | 说明 | 实现方式 |
|------|------|----------|
| **模块化** | 每个功能独立成模块 | 按功能目录划分 app/services/, app/crawler/, app/ai/ |
| **低耦合** | 模块间通过接口通信 | Service层定义抽象接口，具体实现在内部 |
| **可插拔** | 爬虫、AI、Push可替换 | 定义基类/协议，具体实现继承 |
| **数据驱动** | 业务规则不写死 | IP列表、角色列表存数据库，不硬编码 |
| **分层清晰** | 严格的分层架构 | API → Service → Model，不允许跨层调用 |
| **MVP优先** | 先跑通全链路 | 先做一个平台爬虫，再做扩展 |

### 3.3 技术选型理由

| 技术 | 选型理由 |
|------|----------|
| **FastAPI** | 异步支持好（爬虫并发），自动生成API文档，类型安全（Pydantic），适合AI协作 |
| **PostgreSQL** | JSONB支持（情报的images字段），成熟稳定，学校服务器友好 |
| **SQLAlchemy 2.0** | Python ORM标准，异步支持，Alembic迁移 |
| **Playwright** | 比Selenium更快更稳定，支持多浏览器，适合反爬场景 |
| **OpenAI API** | 当前最好的文本结构化提取能力，Prompt即可控制输出格式 |
| **Firebase Cloud Messaging** | 免费、跨平台（iOS/Android/Web），Google生态 |
| **Streamlit** | Python直接写后台，极快出原型，前期够用 |
| **Redis** | 缓存、去重、限频、任务队列（轻量） |
| **Flutter** | 单套代码iOS+Android，Material Design好看，热重载开发快 |

---

## 四、模块划分

### 4.1 后端目录结构

```
app/
├── api/                        # API路由层 — 只做参数校验和响应格式化
│   ├── __init__.py
│   ├── deps.py                 # 公共依赖（get_db, get_current_user）
│   └── v1/
│       ├── __init__.py
│       ├── auth.py             # 注册、登录、Token刷新
│       ├── users.py            # 用户信息、设备注册
│       ├── intelligence.py     # 情报流查询、详情
│       ├── subscriptions.py    # 订阅CRUD
│       ├── notifications.py    # Push记录查询
│       └── purchase.py         # 帮抢登记、记录查询
│
├── models/                     # 数据库模型 — SQLAlchemy ORM
│   ├── __init__.py
│   ├── base.py                 # Base模型（UUID主键、时间戳混入）
│   ├── user.py
│   ├── subscription.py
│   ├── intelligence.py
│   ├── notification.py
│   ├── purchase_request.py
│   └── admin.py
│
├── schemas/                    # Pydantic Schema — API请求/响应验证
│   ├── __init__.py
│   ├── auth.py
│   ├── user.py
│   ├── intelligence.py
│   ├── subscription.py
│   ├── notification.py
│   └── purchase.py
│
├── services/                   # 业务逻辑层 — 核心业务在此
│   ├── __init__.py
│   ├── user_service.py         # 注册、登录、用户管理
│   ├── intelligence_service.py # 情报CRUD、查询、过滤
│   ├── subscription_service.py # 订阅管理
│   ├── matching_service.py     # 订阅↔情报匹配引擎 ★核心★
│   ├── notification_service.py # Push发送、记录管理
│   └── purchase_service.py     # 帮抢订单管理
│
├── crawler/                    # 爬虫模块 — 各平台采集器
│   ├── __init__.py
│   ├── base.py                 # 抽象基类（定义爬虫接口）
│   ├── weibo.py                # 微博爬虫
│   ├── taobao.py               # 淘宝爬虫
│   ├── bilibili.py             # B站爬虫
│   └── manager.py              # 爬虫管理器（调度、去重、异常处理）
│
├── ai/                         # AI解析模块
│   ├── __init__.py
│   ├── parser.py               # OpenAI解析器（文本→结构化）
│   └── prompts.py              # System Prompt模板
│
├── push/                       # Push推送模块
│   ├── __init__.py
│   ├── fcm.py                  # FCM SDK封装
│   └── manager.py              # Push管理器（批量、限频、重试）
│
├── scheduler/                  # 任务调度
│   ├── __init__.py
│   └── tasks.py                # 定时任务定义
│
├── admin/                      # Streamlit管理后台
│   ├── __init__.py
│   ├── app.py                  # 后台入口
│   └── pages/
│       ├── intelligence.py
│       ├── users.py
│       ├── purchase.py
│       └── push.py
│
├── core/                       # 核心基础设施
│   ├── __init__.py
│   ├── config.py               # 配置管理（从.env读取）
│   ├── database.py             # 数据库连接、Session工厂
│   ├── security.py             # JWT生成/验证、密码哈希
│   └── exceptions.py           # 自定义异常
│
└── utils/                      # 工具函数
    ├── __init__.py
    ├── http.py                 # HTTP客户端（带重试、UA轮换）
    ├── logger.py               # 日志配置
    └── helpers.py              # 杂项工具
```

### 4.2 模块职责矩阵

| 模块 | 职责 | 依赖 | 被依赖 |
|------|------|------|--------|
| `api/` | HTTP请求处理 | services | — |
| `models/` | 数据库结构定义 | core/database | services |
| `schemas/` | API数据验证 | — | api |
| `services/` | 业务逻辑 | models, core | api, scheduler |
| `crawler/` | 平台数据采集 | ai, utils | scheduler |
| `ai/` | AI结构化解析 | core/config | crawler |
| `push/` | Push推送 | models, core | services |
| `scheduler/` | 定时任务编排 | crawler, services | — |
| `admin/` | 管理后台界面 | services | — |
| `core/` | 基础设施 | — | 全部 |

### 4.3 模块间数据流

```mermaid
flowchart LR
    subgraph 定时触发
        SCH[scheduler] -->|触发采集| CM[crawler/manager]
    end

    subgraph 采集解析
        CM -->|原始文本| WB[weibo.py]
        WB -->|HTML/JSON| AI[ai/parser]
        AI -->|结构化数据| IS[intelligence_service]
    end

    subgraph 匹配推送
        IS -->|新情报| MS[matching_service]
        SS[subscription_service] -->|用户订阅| MS
        MS -->|匹配结果| NS[notification_service]
        NS -->|FCM| FCM[push/fcm]
    end

    subgraph 用户交互
        API[api/] --> US[user_service]
        API --> SS
        API --> IS
        API --> PS[purchase_service]
        PS --> IS
    end
```

---

## 五、数据库设计

### 5.1 ER图（核心实体关系）

```mermaid
erDiagram
    users ||--o{ subscriptions : "订阅"
    users ||--o{ user_devices : "设备"
    users ||--o{ push_notifications : "接收"
    users ||--o{ purchase_requests : "发起"
    users ||--|| admins : "可为管理员"

    intelligence_items ||--o{ push_notifications : "触发"
    intelligence_items ||--o{ purchase_requests : "关联"

    subscriptions ||--o{ push_notifications : "匹配触发"

    users {
        uuid id PK
        string username UK
        string email UK
        string password_hash
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    subscriptions {
        uuid id PK
        uuid user_id FK
        enum sub_type "ip/character/shop/keyword"
        string sub_value
        boolean is_active
        timestamp created_at
    }

    intelligence_items {
        uuid id PK
        string title
        text description
        jsonb images
        enum source "weibo/taobao/bilibili/official/manual"
        string source_url
        enum event_type "new_release/restock/collab/popup/other"
        string ip_name
        string character_name
        string shop_name
        string product_type
        timestamp release_time
        boolean ai_parsed
        float ai_confidence
        enum status "draft/published/archived"
        timestamp created_at
        timestamp updated_at
    }

    user_devices {
        uuid id PK
        uuid user_id FK
        string fcm_token
        enum platform "ios/android/web"
        boolean is_active
        timestamp created_at
    }

    push_notifications {
        uuid id PK
        uuid user_id FK
        uuid intelligence_id FK
        string title
        text body
        enum status "pending/sent/delivered/failed/read"
        timestamp sent_at
        timestamp created_at
    }

    purchase_requests {
        uuid id PK
        uuid user_id FK
        uuid intelligence_id FK
        string product_name
        string product_url
        integer quantity
        string contact_info
        text notes
        enum status "pending/accepted/processing/completed/failed/cancelled"
        text admin_notes
        timestamp created_at
        timestamp updated_at
    }

    admins {
        uuid id PK
        uuid user_id FK
        enum role "super_admin/admin/operator"
        timestamp created_at
    }
```

### 5.2 表设计说明

#### users — 用户表

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | UUID防遍历，分布式友好 |
| username | VARCHAR(50) UNIQUE | 用户名 | 登录凭证之一 |
| email | VARCHAR(255) UNIQUE | 邮箱 | 登录凭证之一，后续可做邮件通知 |
| password_hash | VARCHAR(255) | 密码哈希 | bcrypt哈希，不存明文 |
| is_active | BOOLEAN | 是否激活 | 支持禁用用户而不删除 |
| created_at | TIMESTAMP | 注册时间 | 审计 + 活跃度分析 |
| updated_at | TIMESTAMP | 更新时间 | 记录最后修改时间 |

#### subscriptions — 订阅表

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | — |
| user_id | UUID FK | 用户 | 关联用户 |
| sub_type | ENUM | 订阅类型 | `ip`/`character`/`shop`/`keyword` 四种类型 |
| sub_value | VARCHAR(100) | 订阅值 | 例如"原神"/"芙宁娜"/"米哈游旗舰店"/"生日系列" |
| is_active | BOOLEAN | 是否启用 | 支持暂停订阅，保留记录 |
| created_at | TIMESTAMP | 创建时间 | — |

> **扩展预留**：未来可以加 `sub_meta` JSONB 字段存储额外筛选条件（价格区间、地区等）

#### intelligence_items — 情报表（核心表）

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | — |
| title | VARCHAR(500) | 标题 | 情报标题，如"原神芙宁娜生日礼盒即将发售" |
| description | TEXT | 描述 | 详细描述 |
| images | JSONB | 图片列表 | `["url1","url2"]`，PostgreSQL JSONB支持索引 |
| source | ENUM | 来源平台 | 记录情报来源，便于追溯 |
| source_url | VARCHAR(2048) | 来源URL | 原始链接，用于去重 |
| event_type | ENUM | 事件类型 | 新品/补货/联动/快闪/其他 |
| ip_name | VARCHAR(100) | IP名 | AI提取或手动填写 |
| character_name | VARCHAR(100) | 角色名 | AI提取或手动填写 |
| shop_name | VARCHAR(200) | 店铺 | AI提取或手动填写 |
| product_type | VARCHAR(100) | 商品类型 | 吧唧/立牌/手办/其他 |
| release_time | TIMESTAMP | 发售时间 | 开售时间，匹配提醒 |
| ai_parsed | BOOLEAN | 是否AI解析 | 标记是否经过AI处理 |
| ai_confidence | FLOAT | AI置信度 | 0-1，用于人工审核优先级 |
| status | ENUM | 状态 | draft→published→archived |
| created_at | TIMESTAMP | 创建时间 | — |
| updated_at | TIMESTAMP | 更新时间 | — |

> **扩展预留**：JSONB字段可随时加属性而不需要改表结构（价格、限量数量、预约链接等）

#### user_devices — 用户设备表

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | — |
| user_id | UUID FK | 用户 | 一个用户多个设备 |
| fcm_token | VARCHAR(500) | FCM Token | 推送目标 |
| platform | ENUM | 平台 | iOS/Android/Web |
| is_active | BOOLEAN | 是否活跃 | Token失效后标记 |
| created_at | TIMESTAMP | 注册时间 | — |

#### push_notifications — 推送记录表

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | — |
| user_id | UUID FK | 接收用户 | — |
| intelligence_id | UUID FK | 关联情报 | 可空（手动推送时无关联情报） |
| title | VARCHAR(200) | 推送标题 | — |
| body | TEXT | 推送内容 | — |
| status | ENUM | 状态 | 追踪送达率 |
| sent_at | TIMESTAMP | 发送时间 | — |
| created_at | TIMESTAMP | 创建时间 | — |

#### purchase_requests — 帮抢登记表

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | — |
| user_id | UUID FK | 发起用户 | — |
| intelligence_id | UUID FK | 关联情报 | 可空 |
| product_name | VARCHAR(500) | 商品名 | — |
| product_url | VARCHAR(2048) | 商品链接 | 可空 |
| quantity | INTEGER | 数量 | — |
| contact_info | VARCHAR(255) | 联系方式 | QQ/微信/手机 |
| notes | TEXT | 备注 | 用户备注 |
| status | ENUM | 状态 | 流程: pending→accepted→processing→completed/failed |
| admin_notes | TEXT | 管理备注 | 管理员填写 |
| created_at | TIMESTAMP | 创建时间 | — |
| updated_at | TIMESTAMP | 更新时间 | — |

#### admins — 管理员表

| 字段 | 类型 | 说明 | 设计理由 |
|------|------|------|----------|
| id | UUID | 主键 | — |
| user_id | UUID FK UNIQUE | 关联用户 | 一个用户一个管理员角色 |
| role | ENUM | 角色 | super_admin/admin/operator，用于权限控制 |
| created_at | TIMESTAMP | 创建时间 | — |

### 5.3 索引设计

```sql
-- users
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);

-- subscriptions
CREATE INDEX idx_subscriptions_user ON subscriptions(user_id);
CREATE INDEX idx_subscriptions_type_value ON subscriptions(sub_type, sub_value);

-- intelligence_items（查询热点）
CREATE INDEX idx_intelligence_status ON intelligence_items(status);
CREATE INDEX idx_intelligence_source ON intelligence_items(source);
CREATE INDEX idx_intelligence_event_type ON intelligence_items(event_type);
CREATE INDEX idx_intelligence_ip ON intelligence_items(ip_name) WHERE ip_name IS NOT NULL;
CREATE INDEX idx_intelligence_char ON intelligence_items(character_name) WHERE character_name IS NOT NULL;
CREATE INDEX idx_intelligence_release ON intelligence_items(release_time) WHERE release_time IS NOT NULL;
CREATE INDEX idx_intelligence_created ON intelligence_items(created_at DESC);
-- 去重索引
CREATE UNIQUE INDEX idx_intelligence_dedup ON intelligence_items(source, source_url);

-- push_notifications
CREATE INDEX idx_notifications_user ON push_notifications(user_id);
CREATE INDEX idx_notifications_status ON push_notifications(status);

-- purchase_requests
CREATE INDEX idx_purchase_user ON purchase_requests(user_id);
CREATE INDEX idx_purchase_status ON purchase_requests(status);
```

---

## 六、开发顺序与里程碑

### 6.1 分阶段规划

```mermaid
gantt
    title 谷友 MVP 开发路线图
    dateFormat  YYYY-MM-DD
    axisFormat  %m/%d

    section Phase 0: 项目骨架
    项目初始化与配置        :p0a, 2026-05-20, 3d
    数据库模型与迁移        :p0b, after p0a, 2d
    核心基础设施            :p0c, after p0a, 2d

    section Phase 1: 用户系统
    用户注册登录API         :p1a, after p0c, 3d
    JWT认证与中间件          :p1b, after p1a, 2d
    管理员系统              :p1c, after p1b, 1d

    section Phase 2: 情报管道
    爬虫框架与基类           :p2a, after p1c, 3d
    微博爬虫（首个平台）      :p2b, after p2a, 3d
    AI解析模块              :p2c, after p2b, 3d
    情报CRUD API            :p2d, after p2c, 2d
    Streamlit情报管理        :p2e, after p2d, 2d

    section Phase 3: 订阅与推送
    订阅CRUD API            :p3a, after p2e, 2d
    匹配引擎                :p3b, after p3a, 3d
    FCM Push集成            :p3c, after p3b, 3d
    定时任务编排             :p3d, after p3c, 2d

    section Phase 4: 帮抢系统
    帮抢登记API             :p4a, after p3d, 2d
    订单管理后台            :p4b, after p4a, 2d
    状态流转                :p4c, after p4b, 1d

    section Phase 5: Flutter前端
    项目初始化              :p5a, after p4c, 2d
    登录注册页面            :p5b, after p5a, 2d
    情报流页面              :p5c, after p5b, 3d
    订阅页面                :p5d, after p5c, 2d
    帮抢页面                :p5e, after p5d, 2d
    我的页面                :p5f, after p5e, 2d

    section Phase 6: 收尾
    后端测试                :p6a, after p5f, 3d
    集成测试                :p6b, after p6a, 2d
    文档 & 报告             :p6c, after p6b, 3d
```

### 6.2 各阶段交付物

| 阶段 | 名称 | 核心交付物 | 可运行验证 |
|------|------|-----------|-----------|
| **P0** | 项目骨架 | 项目结构、数据库表、配置系统、健康检查API | `GET /health` 返回OK |
| **P1** | 用户系统 | 注册/登录API、JWT认证、管理员种子数据 | Postman可测试注册登录 |
| **P2** | 情报管道 | 微博爬虫、AI解析、情报API、Streamlit后台 | 手动触发→查看解析结果 |
| **P3** | 订阅与推送 | 订阅API、匹配引擎、FCM推送 | 新情报→匹配用户→收到Push |
| **P4** | 帮抢系统 | 帮抢API、后台订单管理、状态流转 | 用户提交→后台处理→状态更新 |
| **P5** | Flutter前端 | 完整App（登录、情报、订阅、帮抢、我的） | 完整用户操作流程 |
| **P6** | 收尾 | 测试、文档、报告、PPT | 可演示的完整产品 |

---

## 七、MVP 范围边界

### 7.1 明确包含（IN SCOPE）

| 功能模块 | 具体范围 | 开发阶段 |
|----------|---------|----------|
| 用户系统 | 注册、登录、JWT Token、设备注册 | P1 |
| 情报采集 | 微博平台（首个）、爬虫框架支持后续扩展 | P2 |
| AI解析 | OpenAI解析→IP/角色/类型/时间提取 | P2 |
| 情报管理 | CRUD、状态流转（draft→published→archived） | P2 |
| 订阅系统 | IP/角色/店铺/关键词 四种维度订阅 | P3 |
| 匹配引擎 | 新情报与订阅自动匹配 | P3 |
| Push通知 | FCM推送（单条+批量） | P3 |
| 帮抢登记 | 提交请求、基本信息采集 | P4 |
| 帮抢管理 | 后台订单列表、状态修改 | P4 |
| Streamlit后台 | 情报管理、用户管理、帮抢管理、Push管理 | P2/P4 |
| Flutter App | 登录、情报流、订阅、帮抢、我的页面 | P5 |

### 7.2 明确排除（OUT OF SCOPE — MVP不做）

| 功能 | 排除原因 | 计划阶段 |
|------|---------|---------|
| 社区发帖/评论 | 非核心链路，先验证情报闭环 | P2 |
| 私信/聊天 | 非核心，帮抢通过站外联系方式 | P2 |
| 支付系统 | 法律合规复杂度高，MVP不需要 | P3 |
| 自动抢购脚本 | 法律风险，仅做情报+登记 | TBD |
| AI鉴谷 | 非核心链路 | P2 |
| 推荐算法 | 需要数据积累，MVP做订阅匹配即可 | P3 |
| 二手交易 | 非核心，且涉及支付/物流 | P3 |
| 拼团系统 | 非核心链路 | P2 |
| 地图系统 | 非核心 | 远期 |
|虚拟谷柜/收藏| 非核心 | P2 |
| 店铺系统 | 非核心 | P2 |

### 7.3 MVP 成功标准

1. **自动化闭环**：微博新情报 → 自动采集 → AI解析 → 入库 → 匹配 → Push通知（全自动）
2. **用户订阅**：用户可以订阅特定IP/角色/店铺/关键词，并收到相关Push
3. **帮抢登记**：用户可以提交帮抢请求，管理员可在后台处理
4. **完整前端**：Flutter App覆盖所有MVP功能
5. **可演示**：完成 项目报告 + 演示PPT + 部署文档

---

## 八、风险点与应对策略

### 8.1 技术风险

| 风险 | 严重度 | 概率 | 影响 | 应对策略 |
|------|--------|------|------|----------|
| **爬虫被反爬/封IP** | 🔴高 | 高 | 情报采集中断 | ①降低采集频率 ②使用代理IP池 ③User-Agent轮换 ④优先采集相对开放的接口 ⑤爬虫模块独立，故障不影响主服务 |
| **AI解析准确率低** | 🟡中 | 中 | 情报分类错误、匹配失效 | ①设置置信度阈值 ②低置信度标记为draft人工审核 ③Prompt迭代优化 ④提供后台手动修正入口 |
| **FCM在国内不稳定** | 🔴高 | 高 | Push无法送达 | ①调研替代方案（个推、极光推送）②Push模块接口化，支持切换 ③App端做轮询兜底（5分钟拉取一次） |
| **微博数据格式变化** | 🟡中 | 中 | 爬虫解析失败 | ①解析逻辑与爬取逻辑分离 ②解析失败时入库原始文本 ③监控告警 |
| **OpenAI API费用过高** | 🟡中 | 中 | 运营成本超预期 | ①使用GPT-4o-mini做初步提取 ②批量处理 ③缓存已解析的相似文本 ④后续考虑微调小模型 |

### 8.2 产品风险

| 风险 | 严重度 | 概率 | 影响 | 应对策略 |
|------|--------|------|------|----------|
| **情报质量差（噪声多）** | 🟡中 | 高 | 用户收到无关推送→卸载 | ①AI置信度过滤 ②人工审核draft阶段 ③用户可反馈"不感兴趣" |
| **用户增长慢** | 🟢低 | 中 | 项目数据不够 | ①MVP只验证核心闭环 ②先服务小圈子（如某个特定IP粉丝群） ③后续迭代优化 |
| **帮抢履约问题** | 🟡中 | 中 | 用户投诉 | ①清晰的服务条款 ②状态透明可追踪 ③管理员明确超时策略 |

### 8.3 工程风险

| 风险 | 严重度 | 概率 | 影响 | 应对策略 |
|------|--------|------|------|----------|
| **范围蔓延（Scope Creep）** | 🔴高 | 高 | 项目延期 | ①严格按MVP范围表执行 ②新功能先评估后排队 ③每次开发前做开发分析 |
| **Flutter学习曲线** | 🟡中 | 中 | 前端进度慢 | ①后端优先开发，API先行 ②Flutter可用AI辅助 ③先做最简UI |
| **AI协作质量不稳定** | 🟡中 | 中 | 代码质量波动 | ①维护PROJECT_CONTEXT.md ②每次开发前输出分析 ③Code Review习惯 |

---

## 九、时间规划

### 9.1 总体时间估算

| 阶段 | 内容 | 预估时间 | 人天 |
|------|------|---------|------|
| P0 | 项目骨架 | 5天 | 5 |
| P1 | 用户系统 | 6天 | 6 |
| P2 | 情报管道 | 13天 | 13 |
| P3 | 订阅与推送 | 10天 | 10 |
| P4 | 帮抢系统 | 5天 | 5 |
| P5 | Flutter前端 | 13天 | 13 |
| P6 | 收尾 | 8天 | 8 |
| **合计** | | **~60天（12周）** | **60** |

> **说明**：以上为单人开发估算。如学校课程/其他事务占用，按 50% 时间投入计算，约 24 周（6个月）。

### 9.2 关键里程碑

| 日期 | 里程碑 | 验证标准 |
|------|--------|---------|
| Week 2 | 🎯 项目骨架 + 用户系统完成 | 可注册登录，API文档可用 |
| Week 5 | 🎯 情报管道完成 | 微博自动采集→AI解析→入库可跑通 |
| Week 7 | 🎯 订阅推送完成 | 用户订阅后可收到匹配的Push通知 |
| Week 8 | 🎯 帮抢系统完成 | 用户可提交帮抢，后台可管理 |
| Week 11 | 🎯 Flutter App完成 | 完整用户操作流程在App可跑通 |
| Week 12 | 🎯 交付 | 项目报告 + PPT + 部署文档 |

---

## 十、后续扩展预留

### 10.1 扩展点清单

当前架构中已预留的扩展点：

| 扩展方向 | 预留方式 | 未来接入位置 |
|----------|---------|-------------|
| **新爬虫平台** | `crawler/base.py` 抽象基类 | 新建 `crawler/xxx.py`，在manager注册 |
| **新AI模型** | `ai/parser.py` 接口化 | 实现新的Parser类 |
| **新Push通道** | `push/` 模块接口化 | 新增 `push/jpush.py` 等 |
| **新订阅维度** | `subscriptions.sub_type` ENUM可扩展 | 新增ENUM值，匹配引擎同步更新 |
| **推荐算法** | `matching_service` 可扩展为推荐引擎 | `services/recommendation_service.py` |
| **社区系统** | 独立 `services/community_service.py` | 新API路由组 `/api/v1/community/` |
| **支付系统** | 独立模块 `app/payment/` | 新路由组 + 独立Service |
| **微服务拆分** | Service层已分离 | 各Service可独立部署为微服务 |

### 10.2 技术债务管理

| 债务项 | 当前处理 | 未来偿还计划 |
|--------|---------|-------------|
| Streamlit后台 | 先用Streamlit快速出后台 | 未来可替换为React/Vue管理后台 |
| 无消息队列 | MVP用同步处理 | 情报量大时引入Redis Queue / Celery |
| 无缓存 | 直接读数据库 | 用户量增长后加Redis缓存层 |
| 无监控告警 | 手动检查 | 加Sentry日志 + Grafana面板 |
| 单服务器部署 | 单机部署 | 未来Docker化 + 多实例 |

---

## 附录：关键设计决策记录

| 决策 | 选项 | 选择 | 理由 |
|------|------|------|------|
| 主键类型 | UUID vs 自增ID | UUID | 分布式友好、防遍历、前端可直接生成 |
| 图片存储 | 数据库 vs OSS | JSONB存URL | MVP不引入OSS，url指向原图，不自己存储 |
| 爬虫框架 | Playwright vs Scrapy | Playwright | 需要JS渲染（微博SPA），Scrapy不合适 |
| ORM | SQLAlchemy vs Tortoise | SQLAlchemy 2.0 | 生态成熟，异步支持好，Alembic迁移 |
| 后台框架 | Streamlit vs React | Streamlit | 前期一人开发，Python直接写最快 |
| 后端架构 | 单体 vs 微服务 | 模块化单体 | MVP不需要微服务复杂度，但模块边界清晰以便未来拆分 |
| API版本 | v1 only vs 多版本 | v1 only | MVP阶段无需版本管理，URL前缀预留 `/api/v1/` |

---

> **下一步**：确认本分析文档后，进入 P0（项目骨架）开发。
