# 谷友（GuFriend）— API 文档

> **更新日期**：2026-05-21
> **状态**：全部完成，20 个端点

---

## API 概览

| 模块 | 前缀 | 端点数 | 认证 |
|------|------|--------|------|
| 系统 | `/api/v1/system` | 1 | 无 |
| 认证 | `/api/v1/auth` | 3 | 部分需要 |
| 用户 | `/api/v1/users` | 2 | JWT |
| 情报 | `/api/v1/intelligence` | 3 | 部分需要 |
| 订阅 | `/api/v1/subscriptions` | 4 | JWT |
| 通知 | `/api/v1/notifications` | 2 | JWT |
| 帮抢 | `/api/v1/purchase` | 4 | JWT |

---

## 系统模块

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/system/health` | 健康检查（含数据库状态） |

## 认证模块

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| POST | `/api/v1/auth/register` | 注册 | 无 |
| POST | `/api/v1/auth/login` | 登录（用户名或邮箱） | 无 |
| POST | `/api/v1/auth/refresh` | 刷新 Token | JWT |

## 用户模块

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/v1/users/me` | 获取个人信息 | JWT |
| PATCH | `/api/v1/users/me` | 修改个人信息 | JWT |

## 情报模块

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/v1/intelligence/` | 情报列表（?status=published&page_size=20） | 无 |
| GET | `/api/v1/intelligence/{id}` | 情报详情 | 无 |
| PATCH | `/api/v1/intelligence/{id}` | 修改情报（管理员） | JWT |

## 订阅模块

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/v1/subscriptions/` | 我的订阅列表 | JWT |
| POST | `/api/v1/subscriptions/` | 新增订阅 | JWT |
| PATCH | `/api/v1/subscriptions/{id}` | 启用/禁用 | JWT |
| DELETE | `/api/v1/subscriptions/{id}` | 删除 | JWT |

## 通知模块

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/v1/notifications/` | 我的通知（?limit=50） | JWT |
| PATCH | `/api/v1/notifications/{id}/read` | 标记已读 | JWT |

## 帮抢模块

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/v1/purchase/` | 我的帮抢记录 | JWT |
| POST | `/api/v1/purchase/` | 提交帮抢 | JWT |
| GET | `/api/v1/purchase/{id}` | 帮抢详情 | JWT |
| PATCH | `/api/v1/purchase/{id}` | 修改状态（管理员） | JWT |

---

## 自动文档

启动后端后访问：
- **Scalar**：http://localhost:8080/api-docs

## 默认管理员

```
用户名: admin
密码: admin123456
```
