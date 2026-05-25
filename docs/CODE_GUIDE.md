# 谷友（GuFriend）— 代码结构指南

> 逐文件说明项目结构，方便修改和扩展。

---

## 目录总览

```
GuFriend/
├── app/                        # 后端主代码
│   ├── core/                   # 基础设施（配置/数据库/安全）
│   ├── models/                 # 数据库表 ORM 模型
│   ├── schemas/                # API 请求/响应 Pydantic 模型
│   ├── api/v1/                 # RESTful API 路由
│   ├── services/               # 业务逻辑层
│   ├── crawler/                # 爬虫模块
│   ├── ai/                     # AI 解析模块
│   ├── push/                   # 推送模块
│   ├── admin/                  # Streamlit 可视化界面
│   │   └── views/              # 各页面实现
│   └── utils/                  # 工具函数
├── alembic/                    # 数据库迁移
├── docs/                       # 项目文档
├── tests/                      # 测试
├── .streamlit/                 # Streamlit 配置
├── .env                        # 环境变量（不提交）
├── .env.example                # 环境变量模板
├── pyproject.toml              # 项目依赖
├── alembic.ini                 # 迁移配置
├── test_crawler.py             # 爬虫测试脚本
├── test_ai_parser.py           # AI 解析测试脚本
└── convert_to_pdf.py           # Markdown→PDF 转换工具
```

---

## 一、app/core/ — 基础设施层

> 整个项目的地基。所有模块都依赖这里。

### 1.1 config.py — 全局配置

```python
class Settings(BaseSettings)
```

从 `.env` 文件读取所有配置项，通过 `settings` 单例全局使用。

| 配置项 | 类型 | 说明 |
|--------|------|------|
| APP_ENV | str | 运行模式：development / production |
| APP_NAME | str | 应用名称 |
| DEBUG | bool | 调试模式（开发环境打印SQL） |
| DATABASE_URL | str | 数据库连接地址 |
| is_sqlite | property | 判断是否使用 SQLite |
| JWT_SECRET_KEY | str | JWT 签名密钥 |
| JWT_ALGORITHM | str | JWT 算法（HS256） |
| JWT_EXPIRE_MINUTES | int | Token 有效期（分钟） |
| AI_API_KEY | str | DeepSeek API Key |
| AI_BASE_URL | str | DeepSeek 接口地址 |
| AI_MODEL | str | 模型名称（deepseek-chat） |
| HOST | str | 服务器绑定地址 |
| PORT | int | 服务器端口 |

**用法**：
```python
from app.core.config import settings
print(settings.APP_NAME)
```

---

### 1.2 database.py — 数据库连接

| 组件 | 说明 |
|------|------|
| `engine` | SQLAlchemy 异步引擎（SQLite/PostgreSQL 自动适配） |
| `async_session_factory` | 异步会话工厂，每次请求创建一个新会话 |
| `Base` | ORM 声明式基类，所有模型继承它 |
| `get_db()` | FastAPI 依赖注入函数，返回 AsyncSession |
| `init_db()` | 自动创建所有表（开发环境用，生产用 Alembic） |

**数据库切换原理**：
- SQLite：`sqlite+aiosqlite:///./gufriend.db`（需要 `check_same_thread=False`）
- PostgreSQL：`postgresql+asyncpg://user:pass@host/db`（需要连接池）

代码通过 `settings.is_sqlite` 自动判断并选择对应的引擎参数。

---

### 1.3 security.py — 安全模块

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `hash_password(password)` | password: str | str | bcrypt 哈希密码 |
| `verify_password(plain, hashed)` | plain: str, hashed: str | bool | 验证明文密码 |
| `create_access_token(user_id, username)` | user_id: str, username: str | str | 生成 JWT Token |
| `decode_access_token(token)` | token: str | dict | 验证并解码 JWT |

JWT payload 结构：
```json
{
  "sub": "用户UUID",
  "username": "用户名",
  "exp": "过期时间",
  "iat": "签发时间",
  "type": "access"
}
```

---

### 1.4 exceptions.py — 异常类

| 类 | HTTP 状态码 | 使用场景 |
|----|------------|----------|
| `AppException` | 400 | 业务异常基类 |
| `NotFoundException` | 404 | 资源不存在 |
| `UnauthorizedException` | 401 | 未登录 |
| `ForbiddenException` | 403 | 无权限 |
| `ConflictException` | 409 | 资源冲突（如重复注册） |
| `BadRequestException` | 400 | 请求参数错误 |

所有异常在 `main.py` 中统一捕获并转为 JSON 响应。

---

## 二、app/models/ — 数据库模型

> 每个文件对应一张数据库表。所有模型继承 `Base` + `UUIDMixin` + `TimestampMixin`。

### 2.1 base.py — 基类混入

| 混入类 | 提供的字段 |
|--------|----------|
| `UUIDMixin` | `id: Uuid` — UUID 主键 |
| `TimestampMixin` | `created_at: DateTime` + `updated_at: DateTime` — 自动时间戳 |

---

### 2.2 user.py — 用户表

```python
class User(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "users"
```

| 字段 | 类型 | 说明 |
|------|------|------|
| username | String(50) UNIQUE | 用户名 |
| email | String(255) UNIQUE | 邮箱 |
| password_hash | String(255) | bcrypt 哈希 |
| is_active | Boolean | 是否激活 |

| 关联 | 目标 | 说明 |
|------|------|------|
| subscriptions | Subscription[] | 用户的订阅列表 |
| devices | UserDevice[] | 用户的设备列表 |
| notifications | PushNotification[] | 用户的通知列表 |
| purchase_requests | PurchaseRequest[] | 用户的帮抢列表 |

---

### 2.3 subscription.py — 订阅表

```python
class Subscription(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "subscriptions"

class SubscriptionType(str, Enum):
    IP = "ip"           # 订阅 IP（如"原神"）
    CHARACTER = "character"  # 订阅角色
    SHOP = "shop"       # 订阅店铺
    KEYWORD = "keyword" # 订阅关键词
```

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users.id) | 所属用户 |
| sub_type | String(20) | 订阅类型 |
| sub_value | String(100) | 订阅内容 |
| is_active | Boolean | 是否启用 |

---

### 2.4 intelligence.py — 情报表

```python
class IntelligenceItem(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "intelligence_items"

class IntelSource(str, Enum):   # 来源：weibo/taobao/bilibili/official/manual
class IntelEventType(str, Enum): # 事件：new_release/restock/collab/popup/other
class IntelStatus(str, Enum):   # 状态：draft/published/archived
```

| 字段 | 类型 | 说明 |
|------|------|------|
| title | String(500) | 标题 |
| description | Text | 描述 |
| images | JSON | 图片 URL 列表 |
| source | String(20) | 来源平台 |
| source_url | String(2048) | 原始链接 |
| event_type | String(20) | 事件类型 |
| ip_name | String(100) | IP 名（AI 提取） |
| character_name | String(100) | 角色名 |
| shop_name | String(200) | 店铺名 |
| product_type | String(100) | 商品类型 |
| release_time | DateTime | 发售时间 |
| ai_parsed | Boolean | 是否经过 AI 解析 |
| ai_confidence | Float | AI 置信度 |
| status | String(20) | 发布状态 |

---

### 2.5 notification.py — 设备表 + 推送记录表

```python
class UserDevice(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "user_devices"
    # user_id, fcm_token, platform(ios/android/web), is_active

class PushNotification(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "push_notifications"
    # user_id, intelligence_id, title, body, status, sent_at

class NotificationStatus(str, Enum):  # pending/sent/delivered/failed/read
```

---

### 2.6 purchase_request.py — 帮抢登记表

```python
class PurchaseRequest(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "purchase_requests"

class PurchaseStatus(str, Enum):
    # pending → accepted → processing → completed/failed
    # 或 pending → cancelled
```

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users.id) | 发起用户 |
| intelligence_id | FK(intelligence_items.id) | 关联情报（可空） |
| product_name | String(500) | 商品名 |
| product_url | String(2048) | 商品链接 |
| quantity | Integer | 数量 |
| contact_info | String(255) | 联系方式 |
| notes | Text | 用户备注 |
| admin_notes | Text | 管理员备注 |
| status | String(20) | 帮抢状态 |

---

### 2.7 admin.py — 管理员表

```python
class Admin(Base, UUIDMixin, TimestampMixin)
    __tablename__ = "admins"

class AdminRole(str, Enum):  # super_admin / admin
```

| 字段 | 类型 | 说明 |
|------|------|------|
| user_id | FK(users.id) UNIQUE | 关联用户 |
| role | String(20) | 角色 |
| can_manage_intelligence | Boolean | 情报管理权限 |
| can_manage_purchase | Boolean | 帮抢管理权限 |
| can_push | Boolean | 推送权限 |

| 属性/方法 | 返回 | 说明 |
|-----------|------|------|
| is_super_admin | bool | 是否超级管理员 |
| all_permissions | dict | 权限字典 `{"intel": True, ...}` |

---

### 2.8 crawl_log.py — 采集日志表

```python
class CrawlLog(Base, UUIDMixin)
    __tablename__ = "crawl_logs"
    # source, status(running/success/failed), items_found, items_new
    # error_message, started_at, completed_at
```

---

### 2.9 __init__.py — 模型注册

导入所有模型类，确保 Alembic 能检测到全部 8 张表。`__all__` 列表导出所有公开类和枚举。

---

## 三、app/schemas/ — Pydantic 请求/响应模型

> API 的输入输出格式定义。每个文件对应一个业务域。

### 3.1 auth.py

| 类 | 字段 | 用途 |
|----|------|------|
| `RegisterRequest` | username, email, password | 注册请求 |
| `LoginRequest` | account, password | 登录请求（支持用户名或邮箱） |
| `TokenResponse` | access_token, token_type, user_id, username | Token 响应 |

### 3.2 user.py

| 类 | 字段 | 用途 |
|----|------|------|
| `UserResponse` | id, username, email, is_active, created_at | 用户信息响应 |
| `UserUpdateRequest` | username?, email?, password? | 修改用户（全可选） |

### 3.3 intelligence.py

| 类 | 字段 | 用途 |
|----|------|------|
| `IntelligenceResponse` | 全部情报字段 | 情报响应 |
| `IntelligenceListResponse` | items, total, page, page_size | 分页列表 |
| `IntelligenceUpdateRequest` | title?, ip_name?, ..., status? | 管理员修改 |

### 3.4 subscription.py

| 类 | 字段 | 用途 |
|----|------|------|
| `SubscriptionCreate` | sub_type, sub_value | 新增订阅 |
| `SubscriptionResponse` | id, sub_type, sub_value, is_active, created_at | 订阅响应 |
| `SubscriptionUpdate` | is_active | 启用/禁用 |

### 3.5 notification.py

| 类 | 字段 | 用途 |
|----|------|------|
| `NotificationResponse` | id, title, body, status, created_at | 通知响应 |

### 3.6 purchase.py

| 类 | 字段 | 用途 |
|----|------|------|
| `PurchaseCreate` | product_name, quantity, contact_info, ... | 提交帮抢 |
| `PurchaseResponse` | 全部帮抢字段 | 帮抢响应 |
| `PurchaseStatusUpdate` | status, admin_notes? | 管理员修改 |

---

## 四、app/services/ — 业务逻辑层

> 核心业务逻辑，每个文件一个业务域。API 路由调用这里，这里调用 ORM 模型。

### 4.1 user_service.py — 用户服务

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `register(db, req)` | db, RegisterRequest | TokenResponse | 注册新用户，返回 Token |
| `login(db, req)` | db, LoginRequest | TokenResponse | 验证密码，返回 Token |
| `get_user_by_id(db, user_id)` | db, str | User | 按 ID 查用户 |
| `update_user(db, user, req)` | db, User, UserUpdateRequest | User | 修改用户信息 |
| `create_admin_seed(db)` | db | None | 首次启动创建 admin 账号 |

---

### 4.2 intelligence_service.py — 情报服务

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `parse_and_save_batch(db, raw_items)` | db, List[RawItem] | List[IntelligenceItem] | AI解析→去重→入库 |
| `list_intelligence(db, status, limit, offset)` | db, str, int, int | List[IntelligenceItem] | 分页查询 |
| `count_intelligence(db, status)` | db, str | int | 数量统计 |
| `get_intelligence(db, item_id)` | db, str | IntelligenceItem | 单条详情 |
| `update_intelligence(db, item_id, req)` | db, str, UpdateRequest | IntelligenceItem | 修改情报 |
| `update_intelligence_status(db, item_id, status)` | db, str, IntelStatus | IntelligenceItem | 改状态 |

**重点**：`update_intelligence_status` 在发布（PUBLISHED）时会自动触发匹配引擎和通知创建。

---

### 4.3 subscription_service.py — 订阅服务

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `create_subscription(db, user, type, value)` | db, User, str, str | Subscription | 新增订阅（查重） |
| `list_subscriptions(db, user)` | db, User | List[Subscription] | 用户订阅列表 |
| `get_subscription(db, user, sub_id)` | db, User, str | Subscription | 单条详情 |
| `update_subscription(db, user, sub_id, is_active)` | db, User, str, bool | Subscription | 启用/禁用 |
| `delete_subscription(db, user, sub_id)` | db, User, str | None | 删除 |

---

### 4.4 matching_service.py — 匹配引擎

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `find_matched_users(db, intelligence)` | db, IntelligenceItem | List[str] | 查找匹配的用户 ID |

**匹配逻辑**：
1. 精确匹配：ip_name → 订阅 ip 的用户
2. 精确匹配：character_name → 订阅 character 的用户
3. 精确匹配：shop_name → 订阅 shop 的用户
4. 模糊匹配：新增内容中出现关键词 → 订阅 keyword 的用户
5. OR 逻辑合并，去重返回

---

### 4.5 notification_service.py — 通知服务

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `create_notifications_for_intelligence(db, intel, user_ids)` | db, IntelligenceItem, List[str] | int | 批量创建通知 |
| `list_user_notifications(db, user, limit)` | db, User, int | List[PushNotification] | 用户通知列表 |
| `mark_as_read(db, user, notification_id)` | db, User, str | PushNotification | 标记已读 |

---

### 4.6 purchase_service.py — 帮抢服务

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `create_request(db, user, ...)` | db, User, str×6 | PurchaseRequest | 提交帮抢 |
| `list_user_requests(db, user)` | db, User | List[PurchaseRequest] | 用户帮抢列表 |
| `list_all_requests(db, status)` | db, str | List[PurchaseRequest] | 管理员查全部 |
| `get_request(db, req_id)` | db, str | PurchaseRequest | 单条详情 |
| `update_request_status(db, req_id, status)` | db, str, str | PurchaseRequest | 修改状态 |

---

## 五、app/api/v1/ — RESTful API 路由

> 每个文件定义一个 `router`，在 `main.py` 中注册。职责：参数校验 → 调用 Service → 返回响应。

### 5.1 deps.py — 公共依赖

| 依赖 | 说明 |
|------|------|
| `get_db()` | 注入数据库会话 |
| `get_current_user()` | 从 Authorization Header 提取 JWT，返回 User 对象 |

`get_current_user` 使用 `HTTPBearer` 安全方案，会在 Swagger/Scalar 中显示 🔒 图标。

---

### 5.2 auth.py — 认证接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/auth/register` | POST | 注册，直接返回 Token |
| `/api/v1/auth/login` | POST | 登录，支持用户名或邮箱 |
| `/api/v1/auth/refresh` | POST | 刷新 Token（需登录） |

---

### 5.3 users.py — 用户接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/users/me` | GET | 获取个人信息（需登录） |
| `/api/v1/users/me` | PATCH | 修改个人信息（需登录） |

---

### 5.4 intelligence.py — 情报接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/intelligence/` | GET | 分页查询（支持 status/page/page_size） |
| `/api/v1/intelligence/{id}` | GET | 详情 |
| `/api/v1/intelligence/{id}` | PATCH | 管理员修改 |

---

### 5.5 subscriptions.py — 订阅接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/subscriptions/` | GET | 我的订阅（需登录） |
| `/api/v1/subscriptions/` | POST | 新增订阅（需登录） |
| `/api/v1/subscriptions/{id}` | PATCH | 启用/禁用（需登录） |
| `/api/v1/subscriptions/{id}` | DELETE | 删除（需登录） |

---

### 5.6 notifications.py — 通知接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/notifications/` | GET | 我的通知（需登录） |
| `/api/v1/notifications/{id}/read` | PATCH | 标记已读（需登录） |

---

### 5.7 purchase.py — 帮抢接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/purchase/` | POST | 提交帮抢（需登录） |
| `/api/v1/purchase/` | GET | 我的帮抢（需登录） |
| `/api/v1/purchase/{id}` | GET | 帮抢详情（需登录） |
| `/api/v1/purchase/{id}` | PATCH | 管理员修改状态 |

---

### 5.8 system.py — 系统接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/system/health` | GET | 健康检查（含数据库连接） |

---

## 六、app/crawler/ — 爬虫模块

> 策略模式架构。`BaseCrawler` 定义接口，各平台独立实现。

### 6.1 base.py — 爬虫基类

```python
@dataclass
class RawItem:
    """统一数据结构"""
    platform: str          # 平台
    source_url: str        # 链接
    title: str             # 标题
    content: str           # 正文
    images: List[str]      # 图片列表
    author: str            # 发布者
    published_at: datetime # 发布时间

class BaseCrawler(ABC):
    """抽象基类，所有爬虫继承它"""
    platform_name: str          # 平台标识 (property)
    search_keywords: List[str]  # 搜索关键词 (property)
    fetch() -> List[RawItem]    # 执行采集 (abstract)
    validate(item) -> bool      # 数据校验
```

---

### 6.2 demo.py — 演示爬虫

```python
class DemoCrawler(BaseCrawler):
    platform_name = "demo"
    # 返回 8 条模拟谷圈情报数据
```

用于 MVP 阶段测试全链路。生产环境替换为真实平台爬虫。

---

### 6.3 bilibili.py — B站爬虫

```python
class BilibiliCrawler(BaseCrawler):
    platform_name = "bilibili"
    # 通过 B站搜索 API + WBI 签名采集动态
```

`fetch()` → 遍历关键词列表 → 每个关键词调用 `_search_keyword()` → 解析 JSON 响应 → 去重返回。

注意：B站搜索需要 WBI 签名（`bilibili_sign.py`）。

---

### 6.4 bilibili_sign.py — B站 WBI 签名工具

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `sign_params(params)` | Dict[str,str] | Dict[str,str] | 对参数加 w_rid 和 wts |
| `_get_cached_mixin_key()` | — | str | 懒加载获取 B站签名密钥 |

签名流程：`nav 接口获取密钥 → 拼接混淆 → md5(query + mixin_key) → w_rid`

---

### 6.5 weibo.py — 微博爬虫

```python
class WeiboCrawler(BaseCrawler):
    platform_name = "weibo"
    # 通过微博移动端搜索页面采集（当前需要登录）
```

---

### 6.6 manager.py — 爬虫管理器

```python
class CrawlerManager:
    register(crawler)              # 注册爬虫
    get(name) -> BaseCrawler       # 按平台名获取
    list_platforms() -> List[str]  # 列出所有平台
    run_all(db) -> Dict[str, List[RawItem]]  # 运行全部
    run_one(name, db) -> List[RawItem]       # 运行指定
```

全局实例：`crawler_manager = CrawlerManager()`

---

## 七、app/ai/ — AI 解析模块

### 7.1 parser.py — 解析器

```python
@dataclass
class ParsedIntelligence:
    """AI 解析结果"""
    title, ip_name, character_name, shop_name
    product_type, event_type, release_time, confidence
    platform, source_url, images, author

class AIParser:
    __init__()  # 初始化 DeepSeek 客户端（base_url 从配置读取）
    parse_batch(items: List[RawItem]) -> List[ParsedIntelligence]
    _parse_one(item: RawItem) -> ParsedIntelligence
```

**工作原理**：逐条发送给 DeepSeek → 返回 JSON → 解析为 ParsedIntelligence。

**错误处理**：单条失败不影响其他，低置信度（<0.3）标记但不丢弃。

---

### 7.2 prompts.py — Prompt 模板

| 常量 | 说明 |
|------|------|
| `SYSTEM_PROMPT` | 系统提示词，定义 AI 角色和输出 JSON 格式 |
| `USER_PROMPT_TEMPLATE` | 用户提示词模板，`{today_date} {platform} {author} {title} {content}` |

---

## 八、app/push/ — 推送模块

### 8.1 fcm.py — FCM 适配器

```python
class FCMPushAdapter:
    __init__(credentials_path)  # 初始化 Firebase
    available -> bool            # 是否可用
    send(token, title, body) -> bool  # 发送推送
```

全局实例：`fcm_adapter = FCMPushAdapter(settings.FCM_CREDENTIALS_PATH)`

未配置 FCM 凭证时，推送仅记录到数据库和日志，不影响其他功能。

---

### 8.2 manager.py — Push 管理器

| 函数 | 参数 | 返回 | 说明 |
|------|------|------|------|
| `push_pending_notifications(db)` | db | int | 推送所有待发送通知 |

**工作流**：查 pending 通知 → 获取用户设备 → FCM 发送 → 更新状态(sent/failed)。

---

## 九、app/admin/ — Streamlit 可视化界面

> 用户和管理员的所有操作界面。入口文件 `app.py`。

### 9.1 app.py — Streamlit 入口

**启动**：`.venv\Scripts\streamlit run app/admin/app.py`

**导航逻辑**：
1. 从 `st.session_state.admin_perms` 读取当前用户权限
2. 普通用户：只显示 "🏠 用户中心"
3. 管理员：按权限显示对应页面

```python
if perms.get("intel"):    → + "📋 情报管理"
if perms.get("purchase"): → + "📦 帮抢管理"
if perms.get("push"):     → + "📲 推送管理"
if perms.get("admin"):    → + "👥 管理员管理" + "👤 用户管理"
```

---

### 9.2 views/user_center.py — 用户中心 ⭐

**职责**：核心用户界面。登录/注册、浏览情报、管理订阅、查看通知、提交帮抢。

**函数**：`show()` — Streamlit 入口函数

**页面结构**（登录后）：

| 标签 | 功能 |
|------|------|
| 📋 情报浏览 | 浏览已发布情报，点「帮我抢」提交请求 |
| 🔔 我的订阅 | 添加/删除/禁用 四种维度的订阅 |
| 📬 我的通知 | 查看匹配推送的通知 |
| 🙏 我的帮抢 | 查看提交过的帮抢记录和状态 |

**关键函数**：
- `_login(account, password) → dict` — 登录
- `_register(username, email, password) → str` — 注册
- `_check_admin(user_id) → dict` — 管理员检测+权限
- `_fetch_intelligence(status) → list` — 加载情报
- `_fetch_subscriptions(user_id) → list` — 加载订阅
- `_fetch_notifications(user_id) → list` — 加载通知
- `_fetch_purchases(user_id) → list` — 加载帮抢
- `_add_subscription(user_id, type, value) → bool` — 添加订阅
- `_toggle_subscription(sub_id, is_active)` — 禁用/启用
- `_delete_subscription(sub_id)` — 删除
- `_submit_purchase(user_id, ...) → bool` — 提交帮抢

---

### 9.3 views/intelligence.py — 情报管理

**职责**：管理员审核、发布、归档情报。

**函数**：`show()` — 显示情报列表卡片，每张有发布/归档按钮

| 筛选 | 说明 |
|------|------|
| 状态 | 已发布 / 草稿 / 已归档 |
| 事件类型 | 新品 / 补货 / 联动 / 快闪 |

---

### 9.4 views/purchase.py — 帮抢管理

**职责**：管理员处理帮抢订单，按状态流转。

**函数**：`show()` — 帮抢列表，每张卡片有操作按钮

**按钮流转**：接单 → 处理中 → 完成/失败；或 取消

---

### 9.5 views/admin_mgmt.py — 管理员管理

**职责**：超级管理员创建/删除管理员，分配权限。

**函数**：`show()` — 两个标签页

| 标签 | 功能 |
|------|------|
| 管理员列表 | 显示所有管理员及权限，可删除 |
| 创建管理员 | 创建新管理员，勾选权限 |

**权限字段**：情报管理 / 帮抢管理 / 消息推送

---

### 9.6 views/user_mgmt.py — 用户管理

**职责**：超级管理员查看所有普通用户（不含管理员）。

**函数**：`show()` — 用户列表（用户名、邮箱、状态、注册时间）

---

### 9.7 views/push_mgmt.py — 推送管理

**职责**：管理员手动发送推送（当前为占位，等 FCM 接入）。

---

## 十、app/utils/ — 工具函数

### 10.1 logger.py — 日志配置

```python
def setup_logger(name="gufriend") -> logging.Logger
```

格式：`时间 | 级别 | 模块 | 消息`。开发环境 DEBUG 级别，生产环境 INFO。

全局实例：`logger = setup_logger()`

---

## 十一、根目录文件

### 11.1 main.py — FastAPI 应用入口

```python
app = FastAPI(lifespan=lifespan, docs_url=None)
# 禁用 Swagger，用 Scalar (/api-docs) 代替
```

**lifespan 事件**：
- 启动：自动建表（开发模式）+ 创建管理员种子数据
- 关闭：清理资源

**注册的路由**：7 个 router（system、auth、users、intelligence、subscriptions、notifications、purchase）

**中间件**：CORS（允许跨域）、AppException 全局异常处理

---

### 11.2 其他文件

| 文件 | 作用 |
|------|------|
| pyproject.toml | 项目元数据和依赖声明 |
| alembic.ini | 数据库迁移配置 |
| .env / .env.example | 环境变量 |
| test_crawler.py | 爬虫手动测试脚本 |
| test_ai_parser.py | AI 解析手动测试脚本 |
| convert_to_pdf.py | Markdown 转 PDF 工具 |
| .gitignore | Git 忽略规则 |

---

## 十二、常用修改指南

### 想加一个新的 API 端点？

1. `app/schemas/xxx.py` — 加 Pydantic 请求/响应类
2. `app/services/xxx_service.py` — 加业务逻辑函数
3. `app/api/v1/xxx.py` — 加路由端点
4. `app/main.py` — 注册 router

### 想加一张新的数据库表？

1. `app/models/xxx.py` — 新建 ORM 模型
2. `app/models/__init__.py` — 导入 + `__all__`
3. `.venv\Scripts\alembic revision --autogenerate -m "描述"`
4. `.venv\Scripts\alembic upgrade head`

### 想加一个新的 Streamlit 页面？

1. `app/admin/views/xxx.py` — 新建页面文件（必须有 `show()` 函数）
2. `app/admin/app.py` — 添加导航项 + 路由分支

### 想切换 AI 模型？

`.env` 中改 `AI_BASE_URL` 和 `AI_MODEL`。兼容任何 OpenAI 格式的 API。

### 想加一个新的爬虫平台？

1. `app/crawler/xxx.py` — 继承 `BaseCrawler`
2. 实现 `platform_name`、`search_keywords`、`fetch()`、`validate()`
3. 在 Manager 中注册：`crawler_manager.register(XxxCrawler())`
