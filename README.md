# GuFriend 谷友

GuFriend（谷友）是一个面向二次元谷子消费场景的情报、订阅通知与社区平台。项目当前聚焦三条主线：从多来源采集或人工导入谷子情报，经过管理员审核发布；用户按 IP、角色、店铺、关键词订阅后接收匹配通知；用户在圈子社区中分享开箱、晒谷、痛包、Cos 等内容。

本文档基于 `docs/谷友项目现状审计报告.md`（更新时间：2026-05-31）整理，用于帮助开发者、合作方和潜在投资人快速理解项目现状。

## 项目定位

谷友希望解决谷子用户在信息获取、发售跟踪、同好交流中的三个痛点：

- 情报分散：商品发售、补货、抽选、预售等信息散落在 AmiAmi、Bilibili、微博等平台。
- 错过窗口：用户很难持续盯梢自己关注的 IP、角色、店铺与关键词。
- 社区割裂：购买决策、晒单分享、圈层交流缺少一个围绕“谷子情报”的聚合场。

当前版本采用“情报中台 + 订阅通知 + 轻社区”的 MVP 架构。

## 当前能力

### 情报链路

- 支持爬虫、人工录入、AmiAmi 商品页 HTML 导入。
- 情报默认进入草稿态，由管理员审核后发布。
- 情报状态流转为 `draft -> published -> archived`。
- 情报字段覆盖标题、描述、图片、来源、来源链接、事件类型、IP、角色、店铺、商品类型、发售时间、AI 解析置信度等。
- 情报发布时间、归档时间和草稿入库时间已拆分记录。

### 订阅与通知

- 用户可订阅 IP、角色、店铺、关键词等条件。
- 情报发布后进入订阅匹配链路，并生成用户通知。
- 通知作为情报发布链路的一部分，不再作为独立后台权限暴露。

### 社区

- 管理员可创建圈子。
- 普通登录用户可在已有圈子内发帖。
- 当前支持帖子类型：开箱、晒谷、痛包、Cos。
- 社区管理员可查看全量帖子并封禁违规内容。
- MVP 暂不包含评论、回复、点赞、收藏、私信。

### 后台与用户端

当前 Streamlit 入口为：

```bash
streamlit run app/admin/app.py
```

页面包括：

- 用户中心：情报浏览、社区、我的订阅、我的通知
- 情报管理：需要 `intel` 权限
- 社区管理：需要 `community` 权限
- 管理员管理：需要 `admin` 权限
- 用户管理：需要 `admin` 权限

## 技术架构

项目采用 Python 后端与 Streamlit 管理/用户界面：

```text
入口层        app/main.py
API 层       app/api/v1/
依赖层       app/api/deps.py
服务层       app/services/
流程层       app/workflows/
领域对象层   app/domain/
模型层       app/models/
协议层       app/schemas/
外部对接层   app/crawler/、app/ai/、app/push/
界面层       app/admin/
```

核心技术栈：

- Python >= 3.11
- FastAPI
- Uvicorn
- SQLAlchemy AsyncIO
- Alembic
- SQLite / PostgreSQL（生产可选 `asyncpg`）
- Streamlit
- OpenAI SDK
- httpx
- Playwright（可选爬虫依赖）
- Firebase Admin（可选推送依赖）

## 核心业务链路

```text
情报链路：
爬虫/手动输入/AmiAmi HTML 导入 -> 草稿 -> 管理员发布 -> 订阅匹配 -> 通知

社区链路：
管理员建圈 -> 普通用户发帖 -> 公开 Feed -> 社区管理员治理

订阅链路：
用户关注 IP/角色/店铺/关键词 -> 情报发布时匹配通知
```

## API 入口

FastAPI 应用入口：

```bash
uvicorn app.main:app --reload
```

接口文档：

```text
GET /api-docs
GET /openapi.json
```

当前主要路由：

```text
/api/v1/system
/api/v1/auth
/api/v1/admin
/api/v1/users
/api/v1/intelligence
/api/v1/crawlers
/api/v1/subscriptions
/api/v1/notifications
/api/v1/community
```

健康检查：

```text
GET /api/v1/system/health
```

## 本地开发

依赖以 `pyproject.toml` 为准。推荐流程：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

启动 Streamlit 界面：

```bash
streamlit run app/admin/app.py
```

运行测试：

```bash
pytest
```

如需爬虫或推送能力，可安装对应可选依赖：

```bash
pip install -e ".[crawler,push]"
```

## 权限模型

当前管理员权限分为三类：

```text
intel       情报管理
community   社区治理
admin       管理员与用户管理
```

权限字典：

```text
超级管理员: {"intel": True, "community": True, "admin": True}
普通管理员: {"intel": bool, "community": bool, "admin": False}
```

旧字段 `can_manage_purchase`、`can_push` 可能仍用于数据库兼容，但不作为当前产品权限暴露。

## 已下线与遗留模块

- 帮抢产品入口已下线。
- 当前不再挂载 `/api/v1/purchase`。
- `purchase_requests` / `PurchaseRequest` 仅作为旧迁移和旧数据兼容保留。
- 推送管理不再是独立后台模块，通知由情报发布链路触发。

## 文档索引

- `docs/谷友项目现状审计报告.md`：当前工程骨架、接口、模型与文档现状审计
- `docs/PRD.md`：产品需求文档
- `docs/BP.md`：商业计划书/投资人沟通底稿
- `docs/phase1/`：早期需求、计划、规格与任务
- `docs/phase2/SDD.md`：社区模块系统设计
- `docs/phase3/SDD.md`：后续阶段设计
- `docs/system-design/`：系统总览、架构、数据库、API、爬虫、AI、推送、权限、部署和扩展

## 发展方向

短期重点是打磨“情报准确性、订阅匹配效率、社区内容供给”三个闭环：

- 增强爬虫稳定性与人工兜底导入能力。
- 完善 AI 解析、去重、归类和置信度机制。
- 优化订阅匹配与通知体验。
- 扩展社区互动能力，但保持治理边界清晰。
- 将 Streamlit 原型逐步沉淀为更适合真实用户使用的前端体验。

