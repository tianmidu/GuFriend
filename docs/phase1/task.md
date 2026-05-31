# 谷友 GuFriend Task

## 说明

本文件用于指导 AI 编程助手逐步开发项目。

原则：

1. 不要一次性实现整个系统。
2. 每次只完成一个小模块。
3. 每个任务必须可运行、可测试、可验收。
4. 完成一个任务后再进入下一个任务。
5. 不允许跳过项目结构、数据模型、接口边界。
6. 先 Web MVP，后微信小程序。

---

# Phase 0：项目初始化

## Task 0.1 创建项目结构

目标：

创建前后端分离项目结构。

要求：

- 创建 frontend/web
- 创建 backend
- 创建 README.md
- 创建 .gitignore
- 创建 .env.example

验收标准：

- 项目结构清晰。
- 前后端目录分离。
---

## Task 0.2 初始化后端 FastAPI

目标：

搭建 FastAPI 后端基础项目。

要求：

- 创建 app/main.py
- 创建健康检查接口
- 创建配置模块
- 支持读取 .env
- 支持本地启动

接口：

```http
GET /health
```

响应：

```json
{
  "status": "ok"
}
```

验收标准：

- 后端可以启动。
- 访问 /health 返回 ok。

---

## Task 0.3 初始化前端 Web

目标：

搭建 Web 前端项目。

要求：

- 使用 React 或 Next.js
- 使用 TypeScript
- 创建首页
- 创建基础布局
- 可以调用后端 /health

验收标准：

- 前端可以启动。
- 首页能显示服务状态。

---

# Phase 1：数据库和基础模型

## Task 1.1 接入 PostgreSQL

目标：

后端连接 PostgreSQL。

要求：

- 配置数据库连接
- 接入 SQLAlchemy
- 接入 Alembic
- 创建数据库 session 管理

验收标准：

- 后端可以连接数据库。
- Alembic 可以生成迁移。

---

## Task 1.2 创建 User 模型

目标：

创建用户模型。

字段：

- id
- username
- email
- password_hash
- role
- created_at
- updated_at

验收标准：

- User 表可以迁移生成。
- 字段符合 spec.md。

---

## Task 1.3 创建 IP 模型

目标：

创建 IP 模型。

字段：

- id
- name
- aliases
- description
- cover_url
- category
- status
- created_at
- updated_at

验收标准：

- IP 表可以迁移生成。
- 支持 aliases 数组或 JSON 字段。

---

## Task 1.4 创建 Source 模型

目标：

创建情报来源模型。

字段：

- id
- name
- type
- url
- platform
- trust_level
- is_active
- note
- created_at
- updated_at

验收标准：

- Source 表可以迁移生成。

---

## Task 1.5 创建 Intelligence 模型

目标：

创建情报模型。

字段参考 spec.md。

验收标准：

- Intelligence 表可以迁移生成。
- 支持 image_urls 和 tags。
- 支持 review_status 和 sale_status。

---

## Task 1.6 创建 Wishlist 模型

目标：

创建心愿单模型。

字段：

- id
- user_id
- intelligence_id
- status
- note
- created_at
- updated_at

验收标准：

- Wishlist 表可以迁移生成。
- 与 User、Intelligence 有关联关系。

---

# Phase 2：IP 管理模块

## Task 2.1 创建 IP Schema

目标：

创建 IP 的 Pydantic Schema。

包括：

- IPCreate
- IPUpdate
- IPRead
- IPListItem

验收标准：

- Schema 和模型字段对应。
- 输入输出结构清晰。

---

## Task 2.2 创建 IP Repository

目标：

实现 IP 数据访问层。

方法：

- create_ip
- get_ip_by_id
- list_ips
- update_ip
- delete_ip

验收标准：

- Repository 不包含业务逻辑。
- 只负责数据库操作。

---

## Task 2.3 创建 IP Service

目标：

实现 IP 业务逻辑。

方法：

- create_ip
- get_ip_detail
- list_ips
- update_ip

验收标准：

- Service 调用 Repository。
- API 不直接操作数据库。

---

## Task 2.4 创建 IP API

目标：

实现 IP 接口。

接口：

```http
GET /api/v1/ips
POST /api/v1/ips
GET /api/v1/ips/{ip_id}
PATCH /api/v1/ips/{ip_id}
```

验收标准：

- 可以创建 IP。
- 可以查看 IP 列表。
- 可以查看 IP 详情。
- 可以修改 IP。

---

## Task 2.5 创建 Web IP 管理页面

目标：

创建后台 IP 管理页面。

功能：

- IP 列表
- 新建 IP
- 编辑 IP

验收标准：

- 页面可以调用后端接口。
- 可以完成 IP 的增改查。

---

# Phase 3：情报来源模块

## Task 3.1 创建 Source Schema

目标：

创建 Source 的 Pydantic Schema。

包括：

- SourceCreate
- SourceUpdate
- SourceRead

验收标准：

- 字段符合 spec.md。

---

## Task 3.2 创建 Source Repository

目标：

实现来源数据访问层。

方法：

- create_source
- get_source_by_id
- list_sources
- update_source

验收标准：

- Repository 只负责数据库操作。

---

## Task 3.3 创建 Source Service

目标：

实现来源业务逻辑。

验收标准：

- Service 调用 Repository。
- 支持启用/停用来源。

---

## Task 3.4 创建 Source API

接口：

```http
GET /api/v1/sources
POST /api/v1/sources
GET /api/v1/sources/{source_id}
PATCH /api/v1/sources/{source_id}
```

验收标准：

- 可以创建来源。
- 可以查看来源列表。
- 可以修改来源。

---

## Task 3.5 创建 Web 来源管理页面

目标：

创建后台来源管理页面。

功能：

- 来源列表
- 新建来源
- 编辑来源
- 启用/停用来源

验收标准：

- 页面可以完成来源管理。

---

# Phase 4：AI 情报解析模块

## Task 4.1 创建 AI Parser Prompt

目标：

创建 AI 情报解析 prompt。

要求：

- 输入原始文本
- 输出严格 JSON
- 不确定字段填 null
- 不允许编造
- 输出 confidence
- 输出 risk_notes

验收标准：

- prompt 独立存放。
- prompt 与 spec.md 中的 AI 解析规范一致。

---

## Task 4.2 创建 AI Parser Tool

目标：

封装大模型调用。

方法：

- parse_intelligence_text(raw_text, source_url, image_urls)

验收标准：

- 工具层只负责调用模型。
- 返回原始 JSON。
- 做异常处理。

---

## Task 4.3 创建 AI Parser Service

目标：

实现 AI 解析业务服务。

要求：

- 调用 AI Parser Tool
- 校验 JSON
- 转换为内部结构
- 低置信度标记为需要重点审核

验收标准：

- 输出结构稳定。
- 错误时返回清晰错误信息。

---

## Task 4.4 创建 AI 解析 API

接口：

```http
POST /api/v1/intelligence/parse
```

请求：

```json
{
  "raw_text": "string",
  "source_url": "string",
  "image_urls": []
}
```

验收标准：

- 输入情报文本后返回结构化结果。
- 不直接发布。

---

## Task 4.5 创建 Web AI 解析页面

目标：

后台页面支持粘贴原始情报文本并解析。

功能：

- 输入 raw_text
- 输入 source_url
- 点击 AI 解析
- 展示解析结果
- 支持人工修改

验收标准：

- 管理员可以完成一次 AI 解析流程。

---

# Phase 5：情报管理模块

## Task 5.1 创建 Intelligence Schema

目标：

创建情报相关 Schema。

包括：

- IntelligenceCreate
- IntelligenceUpdate
- IntelligenceRead
- IntelligenceListItem
- IntelligencePublishRequest

验收标准：

- 字段符合 spec.md。

---

## Task 5.2 创建 Intelligence Repository

目标：

实现情报数据访问层。

方法：

- create_intelligence
- get_intelligence_by_id
- list_intelligence
- update_intelligence
- publish_intelligence
- reject_intelligence
- archive_intelligence

验收标准：

- 支持筛选 IP、状态、类型、关键词。
- Repository 不包含业务判断。

---

## Task 5.3 创建 Intelligence Service

目标：

实现情报业务逻辑。

要求：

- 创建草稿
- 保存 AI 解析结果
- 提交审核
- 发布
- 驳回
- 归档

验收标准：

- 状态流转符合 spec.md。
- 不允许未审核直接发布。

---

## Task 5.4 创建 Intelligence API

接口：

```http
GET /api/v1/intelligence
POST /api/v1/intelligence
GET /api/v1/intelligence/{id}
PATCH /api/v1/intelligence/{id}
POST /api/v1/intelligence/{id}/publish
POST /api/v1/intelligence/{id}/reject
POST /api/v1/intelligence/{id}/archive
```

验收标准：

- 可以创建情报。
- 可以查看情报。
- 可以发布情报。
- 可以驳回情报。

---

## Task 5.5 创建后台情报管理页面

功能：

- 情报列表
- 状态筛选
- 编辑情报
- 发布情报
- 驳回情报

验收标准：

- 管理员可以完成完整情报审核发布流程。

---

# Phase 6：前台情报浏览

## Task 6.1 创建首页情报流

目标：

展示已发布情报。

功能：

- 最新情报列表
- 商品图
- 标题
- IP
- 状态
- 发售时间
- 价格

验收标准：

- 只展示 published 情报。
- 支持分页。

---

## Task 6.2 创建筛选功能

筛选条件：

- IP
- 商品类型
- 发售状态
- 关键词

验收标准：

- 筛选条件可组合。
- URL query 可保存筛选状态。

---

## Task 6.3 创建情报详情页

目标：

展示单条情报详情。

验收标准：

- 展示完整商品信息。
- 展示来源链接。
- 展示风险提示。
- 展示 AI 摘要。

---

## Task 6.4 创建 IP 详情页

目标：

展示某个 IP 的详情和相关情报。

验收标准：

- 可查看 IP 信息。
- 可查看该 IP 下的情报。

---

# Phase 7：用户系统

## Task 7.1 实现用户注册

接口：

```http
POST /api/v1/auth/register
```

验收标准：

- 密码加密存储。
- 邮箱唯一。

---

## Task 7.2 实现用户登录

接口：

```http
POST /api/v1/auth/login
```

验收标准：

- 返回 JWT。
- 前端可保存登录状态。

---

## Task 7.3 实现当前用户接口

接口：

```http
GET /api/v1/auth/me
```

验收标准：

- 登录用户可获取自己的信息。

---

## Task 7.4 前端登录注册页面

验收标准：

- 用户可注册。
- 用户可登录。
- 登录后页面状态变化。

---

# Phase 8：关注 IP

## Task 8.1 创建关注 IP API

接口：

```http
POST /api/v1/ips/{ip_id}/follow
DELETE /api/v1/ips/{ip_id}/follow
GET /api/v1/users/me/followed-ips
```

验收标准：

- 用户可关注 IP。
- 用户可取消关注 IP。
- 用户可查看已关注 IP。

---

## Task 8.2 前端关注功能

功能：

- IP 页面显示关注按钮。
- 我的关注页面显示关注 IP。

验收标准：

- 用户可在前端完成关注/取消关注。

---

## Task 8.3 创建关注情报流

接口：

```http
GET /api/v1/users/me/feed
```

验收标准：

- 返回用户关注 IP 下的已发布情报。
- 支持分页。

---

# Phase 9：心愿单

## Task 9.1 创建 Wishlist API

接口：

```http
GET /api/v1/wishlist
POST /api/v1/wishlist
PATCH /api/v1/wishlist/{id}
DELETE /api/v1/wishlist/{id}
```

验收标准：

- 用户可添加心愿。
- 用户可修改状态。
- 用户可删除心愿。

---

## Task 9.2 前端心愿单功能

功能：

- 情报详情页加入心愿单
- 心愿单列表
- 修改状态

验收标准：

- 用户可完整管理心愿单。

---

# Phase 10：内测准备

## Task 10.1 准备种子数据

目标：

录入 2-3 个 IP 的初始数据。

建议：

- 恋与深空
- 原神
- 蓝色监狱

每个 IP 至少录入：

- 10 条情报
- 3 个来源
- 3 种商品类型

验收标准：

- 首页有真实内容。
- 用户可以完成浏览和收藏。

---

## Task 10.2 进行小规模用户测试

目标：

邀请 5-10 位真实用户试用。

观察：

- 是否看得懂页面
- 是否愿意关注 IP
- 是否愿意收藏
- 是否觉得情报有用
- 是否愿意每天看
- 哪些字段最重要

验收标准：

- 输出内测反馈记录。
- 形成下一轮优化任务。

---

# Phase 11：为微信小程序做准备

## Task 11.1 梳理可复用 API

目标：

检查当前 API 是否适合小程序。

要求：

- 不依赖 Web Session
- 使用 Token 鉴权
- 返回结构适合移动端
- 图片地址可直接访问
- 分页清晰

验收标准：

- 输出小程序 API 适配清单。

---

## Task 11.2 设计小程序页面结构

页面：

- 首页情报流
- IP关注
- 情报详情
- 心愿单
- 我的

验收标准：

- 输出小程序页面结构文档。
- 不立即开发小程序。

---

# AI 编程助手工作规则

1. 每次只执行一个 Task。
2. 开始前先阅读 idea.md、plan.md、spec.md、task.md。
3. 不允许自行扩大范围。
4. 不允许提前开发交易、社区、支付、小程序。
5. 所有新增代码必须符合现有目录结构。
6. 所有 API 必须有清晰 Schema。
7. 数据库变更必须有迁移。
8. 业务逻辑必须在 Service 层。
9. 数据库操作必须在 Repository 层。
10. AI 调用必须封装在 Tool 层。
11. Workflow 只做流程编排。
12. 前端不能写死后端数据。
13. 不确定的需求必须先写 TODO，不要乱实现。
14. 每完成一个 Task，必须说明：
    - 改了哪些文件
    - 实现了什么
    - 如何运行
    - 如何测试
    - 下一步建议
