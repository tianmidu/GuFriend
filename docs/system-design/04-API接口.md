# 04 — API 接口

## 总览

20 个端点，7 个路由模块。统一前缀 `/api/v1/`。JWT Bearer 认证。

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
| GET | /intelligence/ | 无 | 分页列表（?status=published） |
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

### 帮抢
| 方法 | 路径 | 认证 | 说明 |
|------|------|------|------|
| POST | /purchase/ | JWT | 提交 |
| GET | /purchase/ | JWT | 我的记录 |
| GET | /purchase/{id} | JWT | 详情 |
| PATCH | /purchase/{id} | 无(暂) | 管理员修改状态 |

## 认证方式

```
Header: Authorization: Bearer eyJhbGci...
```

`get_current_user` 依赖（deps.py）自动解析 Token → 返回 User 对象。

## 新增接口步骤

1. `schemas/xxx.py` → Pydantic 请求/响应类
2. `services/xxx_service.py` → 业务逻辑函数
3. `api/v1/xxx.py` → 路由端点
4. `main.py` → `app.include_router(xxx_router, prefix="/api/v1/xxx")`

---

## 补充记录

（后续新增内容在此追加）
