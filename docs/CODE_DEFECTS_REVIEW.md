# 谷友项目代码缺陷审查

> 审查日期：2026-05-25  
> 修复状态：P0/P1 中的接口权限、越权查看、情报发布通知、推送调度、爬虫日志、依赖声明、生产配置保护已修复或收口；Streamlit 管理页直连数据库已先移除登录权限检查处，其余管理页建议后续继续迁移到管理 API。  
> 审查范围：当前项目代码结构、API 权限、核心业务流、爬虫、推送、配置与依赖。  
> 说明：本文只记录会影响功能正确性、安全性、稳定性和后续扩展的主要问题，不展开代码风格类问题。

---

## 1. 总体判断

当前项目的整体分层方向是对的：FastAPI 负责 API，services 负责业务逻辑，models 负责数据表，Streamlit 负责界面，crawler/ai/push/scheduler 作为独立模块接入。

但代码现在还处在“能跑通主流程，但关键边界没有完全收口”的阶段。最需要优先处理的是：

1. 管理员权限没有真正守住。
2. 帮抢详情存在越权查看风险。
3. 情报发布不会触发订阅匹配和通知。
4. 推送发送没有完整接入调度。
5. Streamlit 部分页面绕过 API 直接操作数据库。

---

## 2. 高风险问题

## 2.1 情报修改接口缺少认证和管理员权限校验

**位置：**

- `app/api/v1/intelligence.py`
- `PATCH /api/v1/intelligence/{item_id}`

当前代码：

```python
@router.patch("/{item_id}", response_model=IntelligenceResponse, summary="修改情报")
async def update_intelligence(
    item_id: str,
    req: IntelligenceUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    item = await intelligence_service.update_intelligence(db, item_id, req)
    return IntelligenceResponse.model_validate(item)
```

**问题：**

这个接口注释写的是“管理员修改情报”，但实际没有：

- `Depends(get_current_user)`
- 管理员身份判断
- 情报管理权限判断

结果是：只要能访问接口的人，都可能修改情报标题、分类、状态。

**影响：**

- 未登录用户可能修改情报。
- 普通用户可能发布/归档情报。
- 恶意请求可能污染核心情报数据。

**建议：**

新增管理员权限依赖，例如：

```python
current_admin = Depends(require_admin_permission("intel"))
```

或者先实现简单版本：

```python
current_user: User = Depends(get_current_user)
```

再查询 `admins` 表判断是否有 `can_manage_intelligence` 或 `super_admin` 权限。

---

## 2.2 帮抢状态修改接口缺少认证和管理员权限校验

**位置：**

- `app/api/v1/purchase.py`
- `PATCH /api/v1/purchase/{req_id}`

当前代码：

```python
@router.patch("/{req_id}", response_model=PurchaseResponse, summary="更新帮抢状态")
async def update_purchase_status(
    req_id: str,
    body: PurchaseStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    req = await purchase_service.update_request_status(
        db, req_id, body.status, body.admin_notes
    )
    return PurchaseResponse.model_validate(req)
```

**问题：**

这个接口注释写的是“管理员修改帮抢状态”，但实际没有登录校验，也没有管理员权限校验。

**影响：**

- 未登录用户可能修改帮抢订单状态。
- 普通用户可能把自己的或别人的订单改成 completed/cancelled/failed。
- 帮抢业务数据不可信。

**建议：**

这个接口至少需要：

```python
current_user: User = Depends(get_current_user)
```

更合理的是加管理员权限：

```python
current_admin = Depends(require_admin_permission("purchase"))
```

---

## 2.3 帮抢详情存在越权查看风险

**位置：**

- `app/api/v1/purchase.py`
- `GET /api/v1/purchase/{req_id}`

当前代码：

```python
async def get_purchase(
    req_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    req = await purchase_service.get_request(db, req_id)
    return PurchaseResponse.model_validate(req)
```

**问题：**

接口虽然拿到了 `current_user`，但查询时没有限制订单属于当前用户。

当前查询逻辑是：

```python
purchase_service.get_request(db, req_id)
```

它只按 ID 查找，不校验 `req.user_id == current_user.id`。

**影响：**

如果用户知道或猜到别人的帮抢 ID，就可能查看别人的帮抢详情，包括商品、联系方式、备注等敏感信息。

**建议：**

普通用户查看时必须限制归属：

```python
req = await purchase_service.get_user_request(db, current_user, req_id)
```

管理员查看全部订单应走单独接口或判断管理员权限。

---

## 2.4 情报发布不会触发订阅匹配和通知

**位置：**

- `app/admin/api_client.py`
- `app/api/v1/intelligence.py`
- `app/services/intelligence_service.py`

当前 Streamlit 发布按钮调用：

```python
api.publish_intelligence(item["id"])
```

对应 API 客户端：

```python
def publish_intelligence(self, item_id: str) -> bool:
    r = self._auth_patch(f"/intelligence/{item_id}", {"status": "published"})
    return r is not None and r.status_code == 200
```

后端最终调用：

```python
item = await intelligence_service.update_intelligence(db, item_id, req)
```

`update_intelligence()` 的行为是直接设置字段：

```python
for key, value in update_data.items():
    setattr(item, key, value)
```

**问题：**

项目里真正会触发匹配和通知的是：

```python
update_intelligence_status()
```

但 API 发布情报时没有调用它。

**影响：**

情报虽然变成了 `published`，但不会执行：

```text
find_matched_users()
create_notifications_for_intelligence()
```

也就是说，用户订阅了 IP/角色/关键词，也可能收不到通知。

**建议：**

在 `update_intelligence()` 中特殊处理 status 字段：

```python
if "status" in update_data:
    await update_intelligence_status(db, item_id, update_data.pop("status"))
```

或者把“发布/归档”拆成专门接口：

```text
POST /api/v1/intelligence/{id}/publish
POST /api/v1/intelligence/{id}/archive
```

发布接口统一调用 `update_intelligence_status()`。

---

## 3. 稳定性问题

## 3.1 依赖声明不完整

**位置：**

- `pyproject.toml`
- `app/main.py`
- `app/admin/*.py`
- `app/crawler/amiami.py`
- `app/push/fcm.py`

代码中实际使用了：

| 依赖 | 使用位置 | 当前问题 |
|------|----------|----------|
| `streamlit` | `app/admin/app.py`、`app/admin/views/*.py` | 没有写入主依赖 |
| `scalar_fastapi` | `app/main.py` | 没有写入主依赖 |
| `playwright` | `app/crawler/amiami.py` | 没有写入主依赖或 extra |
| `firebase_admin` | `app/push/fcm.py` | 可选依赖未声明 |

**影响：**

- 本机可能因为手动装过依赖所以能跑。
- 新机器、部署环境、同学电脑上可能直接启动失败。

**建议：**

把运行必需依赖补进 `dependencies`：

```toml
"streamlit>=1.35.0",
"scalar-fastapi>=1.0.0",
```

把爬虫和推送依赖放到 extras：

```toml
crawler = [
    "playwright>=1.45.0",
]

push = [
    "firebase-admin>=6.5.0",
]
```

---

## 3.2 AmiAmi 爬虫仍保留测试限制

**位置：**

- `app/crawler/amiami.py`

当前代码：

```python
for idx, card in enumerate(cards[:5]):  # 先只取 5 个测试
```

**问题：**

每个关键词只取前 5 个详情页。

**影响：**

- 正式采集会漏数据。
- 管理后台看到的情报数量明显少于真实搜索结果。

**建议：**

改成可配置项，例如：

```python
AMIAMI_MAX_DETAIL_PER_KEYWORD: int = 20
```

开发环境可以设小一点，生产环境再放大。

---

## 3.3 手动运行爬虫不完整记录日志

**位置：**

- `app/crawler/manager.py`
- `app/admin/views/intelligence.py`

当前 `run_all()` 会创建 `CrawlLog`，但 `run_one()` 不会写成功日志。

Streamlit 手动运行爬虫时调用的是：

```python
raw = await cm.run_one(name, db)
```

**问题：**

手动运行成功时，采集日志可能没有记录或记录不完整。

**影响：**

- 管理页“最近采集记录”不准确。
- 排查手动采集问题困难。
- 采集间隔判断依赖最近日志时，可能和实际运行情况不一致。

**建议：**

把日志记录逻辑下沉到 `run_one()`，让 `run_all()` 复用 `run_one()`。

---

## 3.4 推送发送没有接入后台调度

**位置：**

- `app/push/manager.py`
- `app/scheduler/tasks.py`

项目已经有：

```python
push_pending_notifications()
```

但 `scheduler/tasks.py` 当前只跑爬虫和 AI 入库，没有定时调用推送发送。

**影响：**

- 即使创建了 `push_notifications` 记录，也可能一直停留在 `pending`。
- 用户未必能收到真正推送。

**建议：**

在 scheduler 中增加推送循环，或在现有循环里周期性调用：

```python
from app.push.manager import push_pending_notifications

sent = await push_pending_notifications(db)
```

---

## 4. 架构问题

## 4.1 Streamlit 部分页面绕过 API 直接访问数据库

**位置示例：**

- `app/admin/views/admin_mgmt.py`
- `app/admin/views/user_mgmt.py`
- `app/admin/views/intelligence.py`
- `app/admin/views/user_center.py`

当前存在：

```python
from app.core.database import async_session_factory
```

并在页面函数中直接执行：

```python
async with async_session_factory() as db:
    result = await db.execute(...)
```

**问题：**

项目目标架构应该是：

```text
Streamlit -> FastAPI API -> services -> models -> database
```

但当前部分页面是：

```text
Streamlit -> database
```

**影响：**

- 权限逻辑分散在界面和 API。
- 后续如果做 Web/App/小程序，这些能力不能复用。
- 审计、日志、接口权限不统一。
- Streamlit 页面承担了过多后端职责。

**建议：**

逐步新增管理 API：

```text
/api/v1/admin/users
/api/v1/admin/admins
/api/v1/crawlers
/api/v1/crawlers/{name}/run
```

然后让 Streamlit 全部通过 API 调用。

---

## 4.2 管理员权限模型有表，但接口层没有统一依赖

**位置：**

- `app/models/admin.py`
- `app/api/deps.py`

`Admin` 模型已经定义了：

```python
can_manage_intelligence
can_manage_purchase
can_push
is_super_admin
all_permissions
```

但 `app/api/deps.py` 目前只提供：

```python
get_current_user()
```

**问题：**

权限模型存在，但没有统一接到 API 权限检查。

**建议：**

新增类似下面的依赖：

```python
async def get_current_admin(...):
    ...

def require_admin_permission(permission: str):
    ...
```

让所有管理接口都统一使用。

---

## 5. 配置与生产风险

## 5.1 默认 DEBUG 和 JWT 密钥不适合生产

**位置：**

- `app/core/config.py`

当前默认：

```python
DEBUG: bool = True
JWT_SECRET_KEY: str = "dev-secret-key-change-in-production"
```

**问题：**

开发环境没问题，但生产环境如果忘记覆盖，会有安全风险。

**影响：**

- SQL 日志可能泄露敏感信息。
- 默认 JWT 密钥可能导致 token 可伪造。

**建议：**

在生产环境启动时强制检查：

```python
if APP_ENV == "production" and JWT_SECRET_KEY == "dev-secret-key-change-in-production":
    raise RuntimeError("生产环境必须配置 JWT_SECRET_KEY")
```

---

## 5.2 CORS 生产环境过宽

**位置：**

- `app/main.py`

当前配置：

```python
allow_origins=["*"]
```

**问题：**

开发方便，但生产环境应该限制为可信域名。

**建议：**

把 CORS origins 放入 `.env` 配置：

```text
CORS_ORIGINS=http://localhost:8501,https://your-domain.com
```

然后按环境加载。

---

## 6. 文档与代码不一致

已有部分文档提到“自动发布”或“20 个端点”等内容，但当前代码实际表现是：

- 定时爬虫和手动爬虫都把情报保存为 `draft`。
- 发布按钮通过 API 改 `status`，但不会触发通知。
- 当前 `api/v1` 路由实际统计为 18 个接口。

**建议：**

以当前代码为准，逐步更新旧文档，避免后续照文档改代码时走偏。

---

## 7. 建议修复优先级

## P0：先修安全和核心业务正确性

1. 给情报修改接口加认证和管理员权限。
2. 给帮抢状态修改接口加认证和管理员权限。
3. 修复帮抢详情越权查看。
4. 修复情报发布不触发订阅匹配和通知的问题。

## P1：修运行稳定性

1. 补齐 `pyproject.toml` 依赖。
2. 让 `run_one()` 也完整记录 `CrawlLog`。
3. 把 pending 通知发送接入 scheduler。
4. 把 AmiAmi 每关键词最多抓 5 条改成配置项。

## P2：架构收口

1. 新增管理员权限依赖。
2. 新增 crawler/admin 管理 API。
3. Streamlit 页面逐步移除直接数据库访问。
4. 更新旧文档，统一“草稿审核发布”的真实流程。

---

## 8. 最小修复路线

如果只想用最少改动先让系统安全可用，建议按这个顺序：

1. 在 `app/api/deps.py` 增加 `get_current_admin()` 和权限检查。
2. 给 `intelligence.py`、`purchase.py` 的管理接口加权限依赖。
3. 在 `purchase_service.py` 增加“按当前用户查询单条帮抢”的函数。
4. 修改情报发布逻辑，让 status 改为 `published` 时调用 `update_intelligence_status()`。
5. 在 scheduler 里调用 `push_pending_notifications()`。

完成这五步后，核心业务闭环会变成：

```text
爬虫采集 -> AI 解析 -> 草稿入库 -> 管理员发布
    -> 匹配订阅用户 -> 创建通知 -> 后台发送推送
```

这才是谷友这个项目最核心、最应该稳定的主链路。
