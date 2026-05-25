# 谷友（GuFriend）— 项目报告

> **项目名称**：谷友 — 谷圈情报订阅与帮抢平台
> **开发周期**：2026年5月
> **技术栈**：FastAPI + SQLite + DeepSeek + Streamlit

---

## 一、项目背景

### 1.1 问题分析

二次元谷圈用户（买谷人）面临的核心痛点：

1. **信息分散** — 新品发售、补货、联动活动等信息散落在微博、B站、淘宝、官方商城等多个平台
2. **时效压力** — 限定商品往往几分钟内售罄，错过信息等于错过购买机会
3. **人工成本高** — 用户需要天天蹲守多个平台，耗费大量时间和精力

### 1.2 项目定位

谷友是一个面向谷圈用户的**自动化情报订阅与帮抢平台**，核心目标是：

> 让用户不错过发售、不错过补货、不需要天天蹲微博。

---

## 二、系统架构

### 2.1 技术选型

| 层 | 技术 | 选型理由 |
|----|------|----------|
| 后端框架 | FastAPI (Python 3.11) | 异步支持好、自动生成 API 文档、类型安全 |
| 数据库 | SQLite / PostgreSQL | SQLite 开发免安装，PostgreSQL 生产即切换 |
| ORM | SQLAlchemy 2.0 + Alembic | 异步支持、自动迁移 |
| AI | DeepSeek V3 | 中文能力强、兼容 OpenAI SDK、成本极低 |
| 爬虫 | 策略模式架构 | 支持多平台扩展（B站/微博/淘宝） |
| Push | FCM 适配器 | 接口化设计，支持切换推送服务商 |
| 管理后台 | Streamlit | Python 直接写，快速出原型 |

### 2.2 分层架构

```
┌─────────────────────────────┐
│    展示层（Streamlit）       │  ← 用户界面
├─────────────────────────────┤
│    API 层（FastAPI Router）  │  ← 参数校验、认证
├─────────────────────────────┤
│    Service 层               │  ← 核心业务逻辑
├─────────────────────────────┤
│    Model 层（SQLAlchemy）   │  ← 数据库映射
├─────────────────────────────┤
│    Core 层                  │  ← 配置、安全、连接
└─────────────────────────────┘
```

### 2.3 模块划分

| 模块 | 职责 | 核心文件数 |
|------|------|-----------|
| `core/` | 配置、数据库连接、JWT 安全 | 4 |
| `models/` | 8 张数据库表 ORM 定义 | 8 |
| `api/v1/` | RESTful API 路由（20 个端点） | 7 |
| `services/` | 业务逻辑（用户/情报/订阅/匹配/通知/帮抢） | 6 |
| `crawler/` | 爬虫框架 + B站/微博/Demo 实现 | 5 |
| `ai/` | DeepSeek 结构化解析 | 2 |
| `push/` | FCM 推送适配器 | 2 |
| `admin/` | Streamlit 可视化界面 | 3 |

---

## 三、数据库设计

### 3.1 核心表（8 张）

| 表名 | 中文 | 核心字段 |
|------|------|----------|
| users | 用户表 | username, email, password_hash, is_active |
| subscriptions | 订阅表 | sub_type(ip/character/shop/keyword), sub_value |
| intelligence_items | 情报表 | title, source, event_type, ip_name, character_name, release_time, ai_confidence |
| push_notifications | 推送记录 | title, body, status(pending→sent→read) |
| purchase_requests | 帮抢登记 | product_name, quantity, contact_info, status(pending→completed) |
| user_devices | 设备表 | fcm_token, platform |
| admins | 管理员 | role(super_admin/admin/operator) |
| crawl_logs | 采集日志 | source, status, items_found |

### 3.2 设计原则

- 主键统一使用 UUID（分布式友好、防遍历）
- 枚举值使用 Python Enum + 字符串存储（跨数据库兼容）
- 开发环境 SQLite，生产环境 PostgreSQL（一行配置切换）

---

## 四、核心功能实现

### 4.1 自动化情报管道

**采集 → AI 解析 → 入库 → 发布**

1. **数据采集**：爬虫框架采用策略模式，BaseCrawler 定义统一接口，各平台爬虫独立实现
2. **AI 解析**：DeepSeek V3 从原始文本提取结构化信息（IP名、角色名、商品类型、发售时间等），置信度平均 0.90+
3. **情报管理**：支持草稿→发布→归档的状态流转，Streamlit 后台可筛选、审核

### 4.2 订阅与匹配

**用户订阅 → 新情报发布 → 自动匹配 → 生成通知**

- 支持四种订阅维度：IP、角色、店铺、关键词
- 关键词匹配采用模糊搜索（情报标题和正文中包含关键词即匹配）
- OR 逻辑：任一维度匹配即触发通知

### 4.3 帮抢登记

**用户提交 → 管理员接单 → 处理 → 完成**

- 用户在情报卡片上一键提交帮抢请求
- 状态流转：pending → accepted → processing → completed/failed
- 管理员在后台逐单处理

---

## 五、API 接口

总计 **20 个 RESTful API 端点**，通过 FastAPI 自动生成 Swagger 文档。

| 模块 | 端点 | 方法 | 认证 |
|------|------|------|------|
| 系统 | `/api/v1/system/health` | GET | 无 |
| 认证 | `/api/v1/auth/register` | POST | 无 |
| 认证 | `/api/v1/auth/login` | POST | 无 |
| 认证 | `/api/v1/auth/refresh` | POST | JWT |
| 用户 | `/api/v1/users/me` | GET/PATCH | JWT |
| 情报 | `/api/v1/intelligence/` | GET | 无 |
| 情报 | `/api/v1/intelligence/{id}` | GET/PATCH | 无 |
| 订阅 | `/api/v1/subscriptions/` | GET/POST | JWT |
| 订阅 | `/api/v1/subscriptions/{id}` | PATCH/DELETE | JWT |
| 通知 | `/api/v1/notifications/` | GET | JWT |
| 通知 | `/api/v1/notifications/{id}/read` | PATCH | JWT |
| 帮抢 | `/api/v1/purchase/` | GET/POST | JWT |
| 帮抢 | `/api/v1/purchase/{id}` | GET/PATCH | JWT |

---

## 六、核心闭环验证

全链路测试通过：

```
1. 用户注册 → 登录
2. 用户订阅 IP:原神 + 角色:芙宁娜
3. DemoCrawler 产出 8 条模拟数据
4. DeepSeek 解析（置信度 0.85-0.95）
5. 情报发布 → 自动匹配 2 个用户
6. 自动生成 2 条推送通知
7. 用户查看通知 + 提交帮抢
8. 管理员处理帮抢（接单→完成）
```

---

## 七、工程亮点

1. **模块化架构** — 所有模块低耦合，爬虫/Push/AI 可独立替换
2. **数据库双模式** — SQLite 开发 + PostgreSQL 生产，一行配置切换
3. **策略模式爬虫** — BaseCrawler 接口，新增平台只需继承实现
4. **AI 模型可替换** — 兼容 OpenAI SDK 格式，切模型只改配置
5. **UUID 主键** — 分布式友好，SQLite/PostgreSQL 自动适配
6. **全异步** — FastAPI + SQLAlchemy async 全链路

---

## 八、总结

谷友项目在 MVP 阶段完成了从**数据采集、AI 解析、用户订阅、自动匹配、Push 通知到帮抢登记**的完整业务闭环。

技术架构遵循**模块化、低耦合、可插拔**的设计原则，为后续的平台化扩展（社区、拼团、推荐等）预留了清晰的扩展点。
