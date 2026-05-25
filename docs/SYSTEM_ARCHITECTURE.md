# 谷友（GuFriend）— 系统架构全景图

> 整体结构、组件关系、通信方式

---

## 一、三层视角

把系统从外到内分三层来看：

```mermaid
flowchart TB
    subgraph 用户层["用户层（浏览器）"]
        U1[Streamlit 用户界面<br/>localhost:8501]
        U2[Scalar API 文档<br/>localhost:8080/api-docs]
    end

    subgraph 服务层["服务层（FastAPI 后端）"]
        API[API 路由层<br/>接收请求·验证参数·返回结果]
        SVC[Service 业务层<br/>核心逻辑·事务管理]
    end

    subgraph 数据层["数据层"]
        DB[(SQLite 数据库<br/>gufriend.db)]
        MD[models/ ORM 模型<br/>8张表定义]
    end

    U1 & U2 -.->|HTTP 请求| API
    API --> SVC
    SVC --> MD
    MD --> DB
```

**通信方式**：

| 层到层 | 怎么通信 | 协议 |
|--------|---------|------|
| 浏览器 → 后端 | HTTP 请求（GET/POST/PATCH/DELETE） | JSON |
| API → Service | Python 函数调用 | 内存 |
| Service → Model | SQLAlchemy ORM 查询 | SQL |
| Model → 数据库 | 数据库驱动（aiosqlite） | SQLite 协议 |

---

## 二、后端组件全景

```mermaid
flowchart LR
    subgraph CORE["core/ 基础设施"]
        CFG[config.py<br/>配置中心]
        DBC[database.py<br/>数据库连接]
        SEC[security.py<br/>加密·JWT]
        EXC[exceptions.py<br/>异常定义]
    end

    subgraph API["api/v1/ 路由层"]
        AUTH[auth.py<br/>注册·登录·刷新]
        USR[users.py<br/>个人信息]
        INTEL[intelligence.py<br/>情报查询]
        SUB[subscriptions.py<br/>订阅管理]
        NOTIF[notifications.py<br/>通知查看]
        PUR[purchase.py<br/>帮抢登记]
        SYS[system.py<br/>健康检查]
    end

    subgraph SVC["services/ 业务层"]
        US[user_service.py]
        IS[intelligence_service.py]
        SS[subscription_service.py]
        MS[matching_service.py]
        NS[notification_service.py]
        PS[purchase_service.py]
    end

    subgraph EXT["独立功能模块"]
        CR[crawler/<br/>爬虫框架]
        AI[ai/<br/>AI解析器]
        PUSH[push/<br/>推送适配器]
    end

    subgraph MODELS["models/ 数据模型"]
        M1[user.py]
        M2[subscription.py]
        M3[intelligence.py]
        M4[notification.py]
        M5[purchase_request.py]
        M6[admin.py]
        M7[crawl_log.py]
    end

    API --> SVC
    SVC --> MODELS
    MODELS --> CORE
    EXT --> SVC
    EXT --> MODELS
    CORE -.->|被所有模块依赖| API
    CORE -.->|被所有模块依赖| SVC
    CORE -.->|被所有模块依赖| MODELS
    CORE -.->|被所有模块依赖| EXT
```

---

## 三、组件通信关系

每个组件的输入输出：

```mermaid
flowchart TB
    subgraph 入口["系统入口"]
        MAIN[main.py<br/>FastAPI 应用工厂]
    end

    subgraph 请求处理["请求处理链"]
        direction LR
        ROUTER[API Router<br/>参数校验·响应格式化]
        SERVICE[Service<br/>业务规则·事务边界]
        MODEL[Model<br/>表映射·查询构造]
    end

    subgraph 横切["横切关注点"]
        DEPS[deps.py<br/>认证依赖注入]
        LOG[logger.py<br/>日志记录]
    end

    MAIN -->|注册路由| ROUTER
    ROUTER -->|调用函数| SERVICE
    SERVICE -->|ORM查询| MODEL
    DEPS -->|注入到| ROUTER
    LOG -->|被所有模块使用| ROUTER
    LOG -->|被所有模块使用| SERVICE
```

---

## 四、一个请求走过的全部组件

以「用户在已发布情报上点帮我抢」为例：

```mermaid
sequenceDiagram
    participant Browser as 浏览器(Streamlit)
    participant Admin as admin/views/user_center.py
    participant API as api/v1/purchase.py
    participant Svc as services/purchase_service.py
    participant Deps as api/deps.py
    participant Sec as core/security.py
    participant Model as models/purchase_request.py
    participant DB as core/database.py
    participant SQL as SQLite(gufriend.db)

    Browser->>Admin: 点「帮我抢」按钮
    Admin->>Admin: 弹出表单，填联系方式
    Admin->>API: POST /api/v1/purchase/<br/>Body: {product_name, contact_info, ...}<br/>Header: Authorization: Bearer eyJ...
    
    API->>Deps: get_current_user()
    Deps->>Sec: decode_access_token(token)
    Sec-->>Deps: {user_id, username, exp}
    Deps->>DB: get_db()
    DB-->>Deps: AsyncSession
    Deps->>Model: SELECT FROM users WHERE id=?
    SQL-->>Deps: User对象
    Deps-->>API: current_user
    
    API->>Svc: create_request(db, user, product_name, ...)
    Svc->>Model: PurchaseRequest(...)
    Svc->>DB: INSERT INTO purchase_requests
    SQL-->>Svc: OK
    Svc-->>API: PurchaseRequest对象
    
    API-->>Admin: 200 {id, status: "pending", ...}
    Admin-->>Browser: 显示「帮抢请求已提交」
```

---

## 五、独立模块如何接入

三个独立模块（爬虫、AI、推送）不经过 API 层，而是直接连在 Service 层旁边：

```mermaid
flowchart LR
    subgraph 自动化管道["自动化情报管道"]
        CRW[crawler/<br/>采集原始数据] -->|List[RawItem]| AI[ai/parser.py<br/>AI结构化提取]
        AI -->|List[ParsedIntelligence]| IS[intelligence_service.py<br/>去重入库]
        IS -->|发布时触发| MS[matching_service.py<br/>匹配订阅用户]
        MS -->|匹配到的user_id列表| NS[notification_service.py<br/>创建通知记录]
        NS -->|status=pending的通知| PUSH[push/manager.py<br/>批量推送]
    end
```

**为什么这些模块不走 API**：它们是系统内部自动运行的，不需要等用户发 HTTP 请求。爬虫定时跑，AI 跟在后面跑，匹配和推送跟在 AI 后面跑——这是一条自动流水线。

---

## 六、数据存储全貌

```mermaid
erDiagram
    users ||--o{ subscriptions : "一个用户有多个订阅"
    users ||--o{ user_devices : "一个用户有多台设备"
    users ||--o{ push_notifications : "一个用户收到多条通知"
    users ||--o{ purchase_requests : "一个用户提交多个帮抢"
    users ||--|| admins : "一个用户可以是一个管理员"

    intelligence_items ||--o{ push_notifications : "一条情报触发多条通知"
    intelligence_items ||--o{ purchase_requests : "一条情报被多次帮抢"
```

**8 张表的职责一句话**：

| 表 | 存什么 |
|----|--------|
| users | 谁的账号 |
| subscriptions | 谁关注了什么东西 |
| intelligence_items | 有什么情报 |
| push_notifications | 给谁推了什么 |
| user_devices | 用户的手机信息 |
| purchase_requests | 谁在请求帮抢什么 |
| admins | 谁是管理员、有什么权限 |
| crawl_logs | 爬虫跑了多少次、结果如何 |

---

## 七、部署视角

```
一台电脑上跑三个进程：

进程1: uvicorn (FastAPI)
    localhost:8080        ← 后端 API
    职责：处理所有数据读写

进程2: streamlit (Streamlit)
    localhost:8501        ← 用户界面
    职责：展示数据，收集用户操作
    通信：通过 HTTP 请求调用进程1的 API

进程3: ngrok（可选）
    公网URL → 映射到 localhost:8501
    职责：让校外的人也能访问
```

Streamlit 每次用户操作（登录、加订阅、点帮抢），都在背后调用 FastAPI 的接口。用户看不到这个过程，但两个进程一直在对话。

---

## 八、组件依赖规则

```
✅ 合法的调用方向：
    api/ → services/ → models/ → core/
    admin/ → api/
    crawler/ → ai/ → services/
    services/ → push/

❌ 禁止的调用方向：
    models/ → services/     (数据库层不能反向调业务层)
    services/ → api/        (业务层不能反向调路由层)
    core/ → models/         (基础设施不能依赖业务模型)
```

**为什么这样规定**：如果 models 依赖了 services，将来换一个 Service 实现，数据库表要跟着改。这叫做「循环依赖」——改一个东西，所有东西都要动。分层就是为了避免这个。

---

## 九、关键设计决策速查

| 决策 | 选择 | 一句话理由 |
|------|------|-----------|
| 架构风格 | 模块化单体 | 一个人开发，微服务复杂度得不偿失 |
| 数据库 | SQLite→PostgreSQL | 开发免安装，生产一行切换 |
| 认证方案 | JWT | 无状态，天生支持多用户同时用 |
| 爬虫架构 | 策略模式 | 加新平台只加文件，不改旧代码 |
| AI 模型 | DeepSeek V3 | 中文最强，价格最低，兼容 OpenAI 格式 |
| 管理界面 | Streamlit | Python 直接写，一个人快速出原型 |
