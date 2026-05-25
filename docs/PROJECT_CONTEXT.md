# 谷友（GuFriend）— 项目上下文

> **文档类型**：AI协作上下文文档
> **更新日期**：2026-05-19
> **用途**：让AI协作者（Claude）快速理解项目全貌

---

## 项目一句话描述

面向二次元谷圈用户的情报订阅与帮抢平台 — 让用户不错过发售、不需要天天蹲微博。

---

## 当前阶段：MVP

核心闭环：

```
自动采集 → AI解析 → 用户订阅匹配 → Push通知 → 帮抢登记
```

## 技术栈速览

| 层 | 技术 |
|----|------|
| 前端 | Flutter |
| 后端 | FastAPI (Python) |
| 数据库 | PostgreSQL |
| 爬虫 | Playwright |
| AI解析 | OpenAI API |
| Push | Firebase Cloud Messaging |
| 后台 | Streamlit (前期) |

---

## 当前目录结构（规划）

```
GuFriend/
├── app/                    # 后端
│   ├── api/v1/            # REST API
│   ├── models/            # SQLAlchemy ORM
│   ├── schemas/           # Pydantic
│   ├── services/          # 业务逻辑
│   ├── crawler/           # 爬虫
│   ├── ai/                # AI解析
│   ├── push/              # Push推送
│   ├── scheduler/         # 定时任务
│   ├── admin/             # Streamlit后台
│   ├── core/              # 基础设施
│   └── utils/             # 工具
├── docs/                  # 文档
├── tests/                 # 测试
└── frontend/              # Flutter
```

---

## 核心文档索引

| 文档 | 内容 |
|------|------|
| [PROJECT_ANALYSIS.md](./PROJECT_ANALYSIS.md) | 完整项目分析（架构、数据库、开发计划） |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | 架构设计决策 |
| [ROADMAP.md](./ROADMAP.md) | 开发路线图 |
| [AI_RULES.md](./AI_RULES.md) | AI协作规范 |
| [DATABASE.md](./DATABASE.md) | 数据库详细设计 |
| [API.md](./API.md) | API文档 |
| [PHASE_REPORT.md](./PHASE_REPORT.md) | 阶段开发报告 |

---

## MVP范围边界

### ✅ 包含
- 用户注册/登录
- IP/角色/店铺/关键词订阅
- 微博情报自动采集
- AI结构化解析
- 情报流浏览
- Push通知（FCM）
- 帮抢登记 + 后台管理
- Streamlit管理后台

### ❌ 不包含
- 社区/评论/私信
- 支付/自动抢购
- AI鉴谷/推荐算法
- 二手交易/拼团/地图
- 店铺系统

---

## 关键设计约束

1. 所有模块必须低耦合、可插拔
2. 不允许硬编码业务逻辑（IP/角色/平台）
3. 每个新功能开发前必须输出开发分析
4. 每次开发后必须更新文档
5. 代码注释使用中文
6. 优先MVP、优先可运行、优先低复杂度
