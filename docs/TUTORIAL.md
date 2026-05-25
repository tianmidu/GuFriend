# 谷友（GuFriend）— 项目教学

> 按开发顺序讲解，面向初学者。每讲末尾附检查问题，讨论通过后进入下一讲。

---

# 第一讲：P0 — 项目骨架与基础设施

## 一、为什么从这里开始

你有一个想法：做一个谷圈情报平台。但面前是一片空白——没有代码、没有文件夹。

如果上来就写登录功能，你会立刻撞上这些问题：

> "密码加密用什么？"  
> "用户数据存哪里？"  
> "数据库怎么连？"  
> "配置文件放哪？"  
> "项目目录怎么组织？"

这些问题和「谷圈」毫无关系，但**不解决它们，一行功能代码都写不了**。

P0 要做的就是**通水、通电、通煤气、搭厨房架子**。厨师（业务功能）来了就能直接开工。

---

## 二、P0 解决什么问题

```
P0 = 目录骨架 + 配置系统 + 数据库连接 + 安全基础
```

| 组件 | 解决什么 | 没有它的后果 |
|------|---------|------------|
| 目录骨架 | 代码放哪、怎么组织 | 所有文件堆在一起，改一个bug找半小时 |
| 配置系统 | 密码和密钥不写死在代码里 | 换环境要改几十个文件 |
| 数据库连接 | Python能跟数据库说话 | 数据没法存 |
| 安全基础 | 密码加密、Token签发 | 密码明文存储，泄露就完蛋 |

---

## 三、P0 与后续模块的关系

```mermaid
flowchart TD
    P0["P0: 项目骨架
    ────────────
    配置 · 数据库 · 安全 · 异常"]
    
    P0 --> P1["P1: 用户系统
    注册 · 登录"]
    
    P0 --> P2["P2: 情报管道
    采集 · AI · 发布"]
    
    P0 --> P3["P3: 订阅推送
    订阅 · 匹配 · 通知"]
    
    P0 --> P4["P4: 帮抢系统
    登记 · 处理"]
```

P0 不依赖任何模块。但所有模块都依赖 P0。**它是整个项目唯一不可跳过的阶段。**

---

## 四、为什么采用当前技术方案

### 4.1 选型对比

| 需要什么 | 选了什么 | 为什么选它 | 没选的 | 为什么不选 |
|----------|---------|-----------|--------|-----------|
| Web框架 | FastAPI | 异步性能好、自动生成文档、类型安全 | Django | 太重了，适合大型项目 |
| 数据库工具 | SQLAlchemy 2.0 | 最成熟的Python ORM，换数据库不用改代码 | 手写SQL | 换数据库要重写所有查询 |
| 开发数据库 | SQLite | 免安装、一个文件就是数据库 | PostgreSQL | 开发阶段安装配置浪费时间 |
| 密码加密 | passlib + bcrypt | 工业标准，不可逆 | 自己写加密 | 安全领域禁止自己造轮子 |
| Token | python-jose (JWT) | 无状态、自带过期、跨平台标准 | Session | 需要服务器存状态，不利于扩展 |

### 4.2 它们怎么协作的

```
FastAPI 启动
    → config.py 读取 .env 里的配置
    → database.py 连接 SQLite（开发）或 PostgreSQL（生产）
    → security.py 准备好密码哈希和 Token 工具
    → 等待第一个请求
```

四件套全部就绪后，后续任何功能模块直接调用即可，不需要再关心底层细节。

---

## 五、P0 涉及的文件

```
app/core/               ← 基础设施
├── config.py           # 配置中心：从 .env 读所有配置
├── database.py         # 数据库大门：连接、会话、基类
├── security.py         # 安全工具：密码哈希、JWT签发验证
└── exceptions.py       # 错误类型：统一异常定义

app/models/             ← 数据库表定义（骨架先建好，数据以后填）
├── base.py             # 公共字段：UUID主键、时间戳
├── user.py             # 用户表
├── subscription.py     # 订阅表
├── intelligence.py     # 情报表
├── notification.py     # 通知表
├── purchase_request.py # 帮抢表
├── admin.py            # 管理员表
└── crawl_log.py        # 采集日志表

app/main.py             # FastAPI 入口
app/utils/logger.py     # 日志工具
```

---

## 六、每个文件干什么

### 6.1 config.py — 配置中心

所有密码、密钥、地址集中在 `.env` 文件里，代码通过 `settings` 对象读取。

```python
# .env 文件内容
DATABASE_URL=sqlite+aiosqlite:///./gufriend.db
JWT_SECRET_KEY=dev-secret-key
AI_API_KEY=sk-xxxxx

# 代码中读取
from app.core.config import settings
print(settings.DATABASE_URL)  # sqlite+aiosqlite:///./gufriend.db
```

**为什么这样做**：开发环境用 SQLite，生产环境用 PostgreSQL。只改 `.env` 一行，代码不动。

### 6.2 database.py — 数据库大门

做三件事：

1. **建立连接**：读配置里的 `DATABASE_URL`，创建异步引擎
2. **提供会话**：每次请求借一个数据库连接，用完自动归还
3. **定义基类**：`Base` 是所有 ORM 模型的共同祖先

```python
from app.core.database import Base

class User(Base):  # 继承 Base = 这张表归 SQLAlchemy 管
    ...
```

### 6.3 security.py — 安全工具

**密码哈希**：
```
用户输入 "123456"
    → bcrypt 计算 → "$2b$12$乱码..."
    → 存入数据库
    
验证时：
用户再次输入 "123456"
    → bcrypt 比对 → 匹配就通过
```

即使数据库被盗，也看不到原始密码。bcrypt 是**单向的**——哈希后的结果不能反推出原文。

**JWT Token**：
```
登录成功
    → 服务器签发 Token（包含用户ID + 过期时间 + 签名）
    → 浏览器存下
    → 后续请求带着 Token
    → 服务器验证签名 → 知道你是谁，不用再输密码
```

Token 里面的 `exp` 字段是过期时间，默认 24 小时。过期后要重新登录。

### 6.4 exceptions.py — 错误类型

不用在每个地方手写 HTTP 状态码。定义好错误类，框架自动转换：

| 异常类 | HTTP 状态码 | 什么时候触发 |
|--------|------------|------------|
| NotFoundException | 404 | 查的用户/情报不存在 |
| UnauthorizedException | 401 | 没登录或密码错 |
| ForbiddenException | 403 | 没权限 |
| ConflictException | 409 | 用户名已存在 |

---

## 七、数据怎么流动

P0 只提供了一个验证端点：健康检查。别看它简单，它穿过整个地基。

```
浏览器 → GET /api/v1/system/health
    ↓
main.py 接收
    ↓
system.py → health_check()
    ↓
database.py → get_db() 提供连接
    ↓
执行 SELECT 1（测数据库是否活着）
    ↓
返回 {"status": "ok", "database": "ok"}
```

这个请求跑通了 config → database → router → response 全链路。如果返回 `"database": "ok"`，说明地基没问题。

---

## 八、如何验证 P0

```bash
cd d:\GuFriend
.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

浏览器打开 `http://localhost:8080/api-docs`，执行 `/api/v1/system/health`。看到 `"database": "ok"` 即通过。

---

## 九、P0 如何扩展

| 想做什么 | 改哪里 |
|----------|--------|
| 换 PostgreSQL | `.env` 改一行 `DATABASE_URL` |
| 加新配置项 | `config.py` 加字段 + `.env` 加值 |
| 换 Web 框架 | **改不了。这是架构级决策，一开始就必须定。** |

---

## 十、为什么 P0 之后做 P1

地基有了，下一步最自然的：**让人能进来。**

P1（用户系统）直接依赖 P0 的数据库和安全工具。同时 P1 是所有业务功能的前置——订阅需要知道谁在订阅，帮抢需要知道谁在请求。

---

## 第一讲检查问题

1. P0 的四件套是哪四件？每件解决什么问题？

2. 为什么数据库连接要用 SQLAlchemy 而不是直接写 SQL？

3. JWT Token 是干什么的？为什么不用每次输入密码？

4. `.env` 文件和 `config.py` 是什么关系？为什么不能把密码直接写在代码里？

5. 如果健康检查返回 `"database": "error"`，你应该排查哪个文件？

---

> 回答完毕后，告诉我「进入第二讲」。

---

## 第一讲课上讨论记录

**问**：数据库里面都是存什么东西？

**答**：数据库就是能长期保存数据的表格。关了程序数据还在。用户的账号、密码哈希、订阅记录、情报内容都存在 `gufriend.db` 文件里。这个文件里有 8 张表，跟 Excel 的 8 个工作表一样，每行是一条记录。

---

**问**：表存在哪里？访问表要经过 database.py 吗？

**答**：表存在 `d:/GuFriend/gufriend.db` 这个文件里。一个文件就是整个数据库，不需要额外安装软件。Python 代码不能直接打开 `.db` 文件读，必须经过 `database.py` 建立连接 → SQLAlchemy 翻译 → 读到数据。所以不管写什么功能，先通过 `database.py` 拿连接，再通过 `models/` 里的 ORM 类操作数据。简单记：`database.py` 是路，`models/` 是目的地。

---

**问**：健康检查到底在干什么？

**答**：就是一个自检按钮。它的回答告诉两件事——服务器还活着吗（status）、数据库连上了吗（database）。当下次某个功能出问题时，第一个应该访问健康检查，如果它返回错误，说明地基坏了，不用去排查业务代码。它是项目的心跳检测。

---

---

# 第二讲：P1 — 用户系统

## 一、为什么 P0 之后做 P1

P0 把水电煤气通好了。下一步最自然的：**让人能进门**。

```
P0: 房子盖好了
    ↓
P1: 装门锁（注册才能进，登录才能用）
    ↓
P2-P4: 房间里放家具（情报、订阅、帮抢）
```

没有 P1，后面所有功能都失去了意义——你不知道是谁在订阅、谁在帮抢。

---

## 二、P1 解决什么问题

三个核心问题：

| 问题 | 解决方案 |
|------|---------|
| 怎么证明"我是我" | 注册 → 创建唯一账号 |
| 怎么不用每次输密码 | 登录 → 发 Token → 后续请求带 Token |
| Token 过期了怎么办 | 刷新接口 → 旧 Token 换新 Token |

---

## 三、P1 的数据流

```mermaid
sequenceDiagram
    participant 用户 as 浏览器
    participant API as FastAPI
    participant DB as gufriend.db

    用户->>API: POST /auth/register (用户名+邮箱+密码)
    API->>API: 检查用户名是否已存在
    API->>API: bcrypt 加密密码
    API->>DB: INSERT INTO users
    API->>用户: 返回 JWT Token

    Note over 用户,DB: 下次登录

    用户->>API: POST /auth/login (用户名+密码)
    API->>DB: SELECT FROM users WHERE username=?
    API->>API: bcrypt 验证密码
    API->>用户: 返回 JWT Token

    Note over 用户,DB: 后续请求

    用户->>API: GET /users/me (Header带Token)
    API->>API: 验证Token，解出用户ID
    API->>DB: SELECT FROM users WHERE id=?
    API->>用户: 返回用户信息
```

**关键理解**：Token 相当于一张临时通行证。登录时签发，后续带着它就行，不用反复输密码。24 小时后过期，用刷新接口可以换新的。

---

## 四、P1 涉及的文件

```
新增4个文件：
app/schemas/auth.py           # 注册/登录/Tokn 的请求响应格式
app/schemas/user.py           # 用户信息的响应格式
app/services/user_service.py  # 注册、登录、查用户、改信息 的核心逻辑
app/api/v1/auth.py            # 3个认证接口
app/api/v1/users.py           # 2个用户接口

修改2个文件：
app/main.py                   # 注册 auth_router + users_router
app/api/deps.py               # get_current_user（Token解析→当前用户）
```

---

## 五、每个文件负责什么

### 5.1 schemas/auth.py — 认证的数据格式

定义了三样东西：

**注册请求格式**：
```python
class RegisterRequest(BaseModel):
    username: str  # 2-50个字符
    email: str     # 邮箱格式验证
    password: str  # 6-128个字符
```

**登录请求格式**：
```python
class LoginRequest(BaseModel):
    account: str   # 用户名或邮箱都行
    password: str
```

**Token 响应格式**：
```python
class TokenResponse(BaseModel):
    access_token: str  # JWT 字符串
    token_type: str    # "bearer"
    user_id: str       # 用户UUID
    username: str      # 用户名
```

**为什么要单独定义这些**：FastAPI 拿到请求后，先用这些 Schema 检查参数合不合法。比如邮箱格式不对，代码还没执行就返回错误了。这叫「参数校验前置」。

### 5.2 services/user_service.py — 核心业务逻辑

这里是 P1 的**大脑**。API 只负责接收请求和返回结果，真正的逻辑都在这里。

**register() 做了什么**：

```
输入：username, email, password
    ↓
第1步：查 users 表，用户名是否已存在 → 存在报 409
第2步：查 users 表，邮箱是否已存在 → 存在报 409
第3步：bcrypt 加密密码 → password_hash
第4步：INSERT INTO users 一条新记录
第5步：生成 JWT Token
    ↓
输出：Token（注册成功就是登录状态）
```

**login() 做了什么**：

```
输入：account（用户名或邮箱）, password
    ↓
第1步：查 users 表，同时匹配 username 列和 email 列
第2步：找到了吗 → 没找到报 401
第3步：账号被禁用了吗 → 禁用了报 401
第4步：bcrypt 验证密码 → 不对报 401
第5步：生成 JWT Token
    ↓
输出：Token
```

**注意第 2-4 步返回的都是同一个错误 "用户名或密码错误"**。这是安全设计——不能让攻击者知道到底是账号不存在还是密码错误，减少信息泄露。

**create_admin_seed() 做了什么**：

启动时自动检查——如果 admins 表是空的，自动创建一个超级管理员：

```
用户名: admin
密码: admin123456
```

这就是你之前用来登录后台的那个 admin 账号的来源。

### 5.3 api/v1/auth.py — 认证接口

三个端点：

| 端点 | 干什么 | 需要登录吗 |
|------|--------|-----------|
| `POST /auth/register` | 注册 | 不需要 |
| `POST /auth/login` | 登录 | 不需要 |
| `POST /auth/refresh` | 刷新Token | **需要**（带旧Token） |

**代码很薄**——每个端点只做两步：拿参数 → 调 service。不做任何业务逻辑。

### 5.4 api/v1/users.py — 用户接口

两个端点：

| 端点 | 干什么 | 需要登录吗 |
|------|--------|-----------|
| `GET /users/me` | 看自己的信息 | **需要** |
| `PATCH /users/me` | 改自己的信息 | **需要** |

这里用到了 `get_current_user` 依赖（在 `deps.py` 里）。它自动从请求头里提取 Token，解出当前是哪个用户。

### 5.5 api/deps.py — 公共依赖

```python
async def get_current_user(...):
    # 1. 从请求头取出 Authorization: Bearer xxx
    # 2. 用 security.py 验证 Token 签名和过期
    # 3. 解出 user_id
    # 4. 查数据库找用户
    # 5. 返回 User 对象
```

这个函数不需要每个接口自己写——谁需要登录验证，就在参数里声明 `Depends(get_current_user)`。FastAPI 自动注入。

---

## 六、如何验证 P1

**启动后端**（如果没在跑）：
```bash
cd d:\GuFriend
.venv\Scripts\uvicorn app.main:app --reload --host 0.0.0.0 --port 8080
```

**方法一**：打开 `http://localhost:8501`（Streamlit 用户中心），用注册+登录测试。

**方法二**：打开 `http://localhost:8080/api-docs`，依次测试三个认证接口。

**验证清单**：

- [ ] 注册一个新用户 → 返回 Token → `user_id` 是一串 UUID
- [ ] 用用户名登录 → 返回 Token
- [ ] 用邮箱登录 → 返回 Token
- [ ] 错误密码登录 → 返回 401
- [ ] 带 Token 访问 `GET /users/me` → 返回用户信息
- [ ] 不带 Token 访问 `GET /users/me` → 返回 401
- [ ] 修改用户名 → 成功

---

## 七、常见问题排查

| 现象 | 原因 | 看哪个文件 |
|------|------|-----------|
| 注册返回 409 | 用户名/邮箱已存在 | `user_service.py` 查重逻辑 |
| 登录返回 401 | 密码不对或账号被禁用 | `user_service.py` login() |
| Token 相关接口全 500 | UUID 没转换 | `deps.py` 的 `get_current_user` |
| 找不到 Authorize 按钮 | 安全方案没注册 | `deps.py` 要用 `HTTPBearer` |

---

## 八、为什么 P1 之后做 P2

用户系统做完了，人能进来了。但进来之后没东西看——页面上空空荡荡。

下一步自然是从外面搞数据进来：**P2 情报管道**。让系统自动去微博、B站采集谷圈信息，用 AI 提取关键信息，存到情报表里。

这样 P1 的用户才能看到内容，P3 的订阅才有东西可以匹配。

---

## 第二讲检查问题

1. 注册和登录有什么区别？为什么注册成功直接返回 Token？

2. 密码是明文存储的吗？如果不是，用的是哪个文件的什么函数？

3. `get_current_user` 在哪个文件？它干了什么？

4. 如果你写一个新接口，需要知道是哪个用户在调用，你应该怎么拿到当前用户？

5. `admin` 账号是哪来的？在哪个文件的哪个函数里创建的？

---

> 回答完毕后告诉我「进入第三讲」。
