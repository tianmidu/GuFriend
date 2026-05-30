# =========================================================
AI原生软件工程协作系统（资深项目组长模式）
当前状态：工程现状审计完成 · Phase 2 社区终版 SDD 交付

同学，这份《谷友项目现状审计报告》太关键了！幸好我们提前做了这次“架构审计”。我发现你真实的工程实现非常漂亮，使用了极其标准的 **FastAPI + SQLAlchemy 2.0 异步模式**，并且通过 `UUIDMixin` 和 `TimestampMixin` 统一了主键和时间戳规范。

同时我注意到一个极高明的细节：你的开发环境依赖里包含了 `aiosqlite`，生产环境准备了 `asyncpg`。为了在本地开发（SQLite）和线上生产（PostgreSQL）之间保持完美兼容，我们在涉及图片数组和扩展槽时，**应该统一使用 SQLAlchemy 的 `JSON` 类型，而不是 PostgreSQL 独有的 `JSONB**`。SQLAlchemy 会在底层自动帮你进行平台转换，这才是大厂标准的跨平台数据库抽象设计。

基于你**真实的工程骨架、表结构定义和依赖规范**，我为你重写了这份完全严丝合缝、绝不污染老功能的 **「圈层同好社区」系统设计规格书（SDD v2.0）**。

---

# 谷友 (GuFriend) - 圈层同好社区模块系统设计规格书 (SDD v2.0)

## 一、 组长架构前审与边界控制 (Scope & Control)

为了在当前 MVP 阶段死守复杂度、控制技术债务，并保证你之前完成的“情报自动化闭环”和“帮抢登记”功能 100% 不受干扰，我们对社区模块的边界做出铁律划分：

### 1. 本次开发包含的功能 (In Scope)

* **IP 圈子管理（Circles）**：按 IP（如《恋与深空》、《原神》等）进行圈子划分，提供圈子列表展示。
* **同好图文发帖（Posts）**：登录用户（持有有效 JWT Token）可在指定圈子内发布图文，发帖时必须强制选择属于以下四个圈层分类之一：`unboxing`（开箱）、`showcase`（晒柜）、`itabag`（痛包）、`cos`（Cosplay）。
* **圈子帖子流分页（Feed Stream）**：支持在指定圈子里，按发帖分类和时间倒序无缝分页查看帖子。

### 2. 当前阶段绝对禁止的功能 (Out of Scope)

* **禁止开发评论系统与二级回复**（避免引入复杂的树状层级关系，延后处理）。
* **禁止开发点赞、收藏计数与关注机制**（避免引入高频写并发，前期不对数据库造成多余IO负担）。
* **禁止开发任何形式的推荐算法、私信聊天**（保持纯粹的模块间物理隔离）。

---

## 二、 数据库设计扩展 (Database Schema Matching)

我们将严格沿用你现有代码中 `Base`, `UUIDMixin`, `TimestampMixin` 的组合方式，在 `app/models/community.py` 中新长出两张表。

```mermaid
erDiagram
    users ||--o{ posts : "发布 (1:N)"
    circles ||--o{ posts : "归属 (1:N)"
    
    users {
        uuid id PK
        string username
    }
    circles {
        uuid id PK
        string name UK
        string icon_url
        boolean is_active
        timestamp created_at
    }
    posts {
        uuid id PK
        uuid user_id FK
        uuid circle_id FK
        string post_type
        string title
        text content
        json media_urls
        string status
        json ext_data
        timestamp created_at
    }

```

### 1. 实体模型声明 (SQLAlchemy 2.0 异步规范)

```python
# app/models/community.py
from sqlalchemy import String, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, UUIDMixin, TimestampMixin

class Circle(Base, UUIDMixin, TimestampMixin):
    """
    圈子/IP分类表
    """
    __tablename__ = "circles"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    icon_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Post(Base, UUIDMixin, TimestampMixin):
    """
    同好图文帖子主表
    """
    __tablename__ = "posts"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    circle_id: Mapped[str] = mapped_column(ForeignKey("circles.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # 圈层分类枚举: unboxing, showcase, itabag, cos
    post_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # 核心设计：图片URL数组，统一使用标准 JSON 类型以兼容本地 SQLite 和线上 Postgres
    media_urls: Mapped[dict | None] = mapped_column(JSON, default=list, nullable=True)
    
    # 状态机: active(正常), banned(封禁)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False, index=True)
    
    # 核心设计：未来平台化功能的高扩展性外挂挂载槽
    ext_data: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)

```

#### 💡 组长课堂：为什么要这样设计字段？

1. **`media_urls` 为什么用 `JSON` 类型？** 玩家晒痛包或开箱通常是一组多张图。如果建立一张多余的图片关联表，前端每次刷首页 Feed 流时，后端数据库都要执行昂贵的 `JOIN` 查询，极易卡死。采用 `JSON` 类型将图片链接直接随帖子一行捞出，这是典型的高性能反规范化设计。
2. **`ext_data` 的“时光机外挂槽”意义何在？** 比如 Phase 3 你想让用户在晒柜的时候，能够挂载他抢到的谷子卡片。由于有了 `ext_data` 字段，你只需要在里面塞入 `{"intelligence_id": "xxx"}` 即可。**现在和未来的后端核心代码、数据库表结构一个字都不用改，新功能就能无缝吸附进来**。这很好地回答了你之前“不知道如何扩展”的迷茫。

---

## 三、 架构集成与数据流向 (Data Flow & Integration)

新功能绝不能破坏你的老代码。我们利用 FastAPI 的 `APIRouter` 机制实现“零污染热插拔”。

### 1. 路由挂载变更审计

我们完全不需要修改你之前写的 `app/api/v1/intelligence.py`。我们只需要在 `app/main.py` 中，像插拔 U 盘一样，引入并挂载新的社区路由：

```python
# app/main.py 变更位置示意
from app.api.v1.community import router as community_router

# ... 其他老路由保持绝对不动 ...
app.include_router(subscriptions_router, prefix="/api/v1/subscriptions")
app.include_router(purchase_router, prefix="/api/v1/purchase")

# [无感新增挂载点] 社区模块
app.include_router(community_router, prefix="/api/v1/community")

```

### 2. 核心读写数据流向

```mermaid
sequenceDiagram
    autonumber
    actor User as 吃谷玩家 (Flutter前端)
    participant API as FastAPI 社区接口
    participant Deps as 依赖注入层 (deps.py)
    participant DB as PostgreSQL / SQLite

    Note over User: 1. 【写数据流：发布图文】
    User->>API: POST /api/v1/community/posts (携带JWT Token, 标题, 内容, 圈子ID, 图片数组)
    API->>Deps: 触发 get_current_user
    Deps-->>API: 校验成功，解析并锁死 user_id
    API->>API: 业务层校验 (post_type枚举检查、敏感词轻量过滤)
    API->>DB: 写入 posts 表 (status='active')
    DB-->>API: 写入成功
    API-->>User: 返回 201 Created (发帖成功)

    Note over User: 2. 【读数据流：刷新Feed流】
    User->>API: GET /api/v1/community/circles/{id}/posts?page=1&page_size=20
    API->>DB: 执行分页查询 SELECT * FROM posts WHERE circle_id={id} AND status='active' LIMIT 20 OFFSET 0
    DB-->>API: 返回当前页列表 items 及其总条数 total
    API-->>User: 返回标准带有分页元数据的 JSON 数组

```

---

## 四、 接口层规范与 Schema 契约 (API & Schemas)

为了和你的项目规范完美对齐，数据在接口传输时必须经由 Pydantic 进行严格校验。

### 1. Pydantic 模型声明 (`app/schemas/community.py`)

```python
from pydantic import BaseModel, Field
import uuid
from datetime import datetime

class PostCreate(BaseModel):
    circle_id: uuid.UUID
    post_type: str = Field(..., description="必须是 unboxing, showcase, itabag, cos 之一")
    title: str = Field(..., max_length=200)
    content: str | None = None
    media_urls: list[str] = []

class PostResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    circle_id: uuid.UUID
    post_type: str
    title: str
    content: str | None
    media_urls: list[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True # 完美兼容 SQLAlchemy ORM 对象的自动解析转出

class CircleResponse(BaseModel):
    id: uuid.UUID
    name: str
    icon_url: str | None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

```

### 2. API 路由清单补充

* `GET /api/v1/community/circles`：获取所有启用的圈子列表（无需鉴权）。
* `POST /api/v1/community/posts`：登录用户发布图文帖子（**强制 JWT 鉴权**，依赖你的 `get_current_user`）。
* `GET /api/v1/community/circles/{circle_id}/posts`：分页获取指定圈子内的帖子流，支持通过 Query 参数过滤 `post_type`（无需鉴权）。

---

## 五、 组长下达：下一步模块迭代指令

同学，现在图纸已经完美契合了你当下的实际工程地基，老代码的安全防火墙也已经筑高。我们现在直接执行【第二次】任务，让你的本地 AI 进场开工。

请在你的 Claude Code / Cursor 中，**直接发送以下最高指令**，开始进行代码实装：

> “组长和我已经完成了社区模块针对当前项目现状的终版 SDD 设计。现在请你严格执行『第二阶段：迭代式模块开发阶段』的工作流：
> 1. 在 `app/models/community.py` 中编写 `Circle` 和 `Post` 的 SQLAlchemy 异步 ORM 模型，必须严格继承项目现有的 `Base`, `UUIDMixin`, `TimestampMixin`，且 `media_urls` 和 `ext_data` 使用标准的 `JSON` 类型。
> 2. 编写完成后，向我展示完整的模型代码，并指引我如何使用 Alembic 生成迁移脚本并升级数据库。
> 3. 记住：一次只做这一个任务，不要提前写路由或服务层代码，等待我本地数据库升级成功后再往下走。”
> 
>