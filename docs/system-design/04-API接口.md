# 04 — API 接口

## 总览

已包含系统、认证、用户、情报、订阅、通知、爬虫、管理员、社区等路由模块。统一前缀 `/api/v1/`。JWT Bearer 认证。

## 接口清单

### 系统
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | /system/health | 无 | 健康检查 |

### 认证
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | /auth/register | 无 | 注册。返回 Token |
| POST | /auth/login | 无 | 登录。用户名或邮箱 |
| POST | /auth/refresh | JWT | 刷新 Token |

### 用户
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | /users/me | JWT | 个人信息 |
| PATCH | /users/me | JWT | 修改信息 |

### 情报
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | /intelligence/ | 无 | 分页列表，支持 `status`、`sort_by`、`sort_order` |
| GET | /intelligence/{id} | 无 | 详情 |
| PATCH | /intelligence/{id} | 无 | 管理员修改 |

### 订阅
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | /subscriptions/ | JWT | 我的订阅 |
| POST | /subscriptions/ | JWT | 新增 |
| PATCH | /subscriptions/{id} | JWT | 启用/禁用 |
| DELETE | /subscriptions/{id} | JWT | 删除 |

### 通知
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | /notifications/ | JWT | 我的通知 |
| PATCH | /notifications/{id}/read | JWT | 标记已读 |

### 社区
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| GET | /community/circles | 无 | 获取启用圈子列表 |
| POST | /community/circles | 社区管理员 JWT | 创建圈子 |
| POST | /community/posts | JWT | 登录用户发布图文帖子 |
| GET | /community/circles/{circle_id}/posts | 无 | 分页获取圈子 Feed，可用 `post_type` 过滤 |
| GET | /community/posts | 社区管理员 JWT | 管理员查看帖子列表，可按状态/圈子过滤 |
| PATCH | /community/posts/{post_id}/ban | 社区管理员 JWT | 封禁帖子，公开 Feed 不再展示 |

## 认证方式

```
Header: Authorization: Bearer eyJhbGci...
```

`get_current_user` 依赖（deps.py）自动解析 Token → 返回 User 对象。

## 情报排序规则

`GET /api/v1/intelligence/` 支持由前端传入排序规则：

| 参数 | 可选值 | 说明 |
|------|--------|------|
| sort_by | created_at | 按采集/创建时间排序，默认值 |
| sort_by | release_time | 按发售时间排序 |
| sort_by | source | 按来源平台排序 |
| sort_order | desc | 降序，默认值 |
| sort_order | asc | 升序 |

示例：

```text
GET /api/v1/intelligence/?status=published&sort_by=release_time&sort_order=asc
```

## 新增接口步骤

1. `schemas/xxx.py` → Pydantic 请求/响应类
2. `services/xxx_service.py` → 业务逻辑函数
3. `api/v1/xxx.py` → 路由端点
4. `main.py` → `app.include_router(xxx_router, prefix="/api/v1/xxx")`

---

## 补充记录

### Phase 2 社区模块

社区模块 API 仅承载圈子和帖子 MVP：

- `post_type` 固定为 `unboxing / showcase / itabag / cos`
- 发帖必须携带 JWT，由 `get_current_user` 锁定 `user_id`
- Feed 只返回 `active` 状态帖子
- 当前阶段不提供评论、回复、点赞、收藏、私信接口
