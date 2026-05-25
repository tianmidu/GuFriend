# 谷友（GuFriend）— 系统设计文档

> **面向读者**：指导教师、项目评审
> **文档定位**：阐述系统设计思路、架构决策、技术选型理由

---

## 一、问题分析

### 1.1 领域背景

二次元周边商品（俗称"谷子"）市场具有以下特征：

- **时效性极强**：限定商品常在开售后几分钟内售罄
- **信息高度分散**：发售情报散落在微博、B站、淘宝、官方商城等多个平台
- **用户信息焦虑**：爱好者需要持续关注多个信息源，耗费大量精力

### 1.2 核心痛点

| 痛点 | 现状 | 影响 |
|------|------|------|
| 信息获取成本高 | 手动刷微博/B站/淘宝 | 每天消耗数小时 |
| 遗漏概率大 | 多人同时抢购，信息稍纵即逝 | 错过限定发售 |
| 帮抢流程混乱 | 微信/QQ群口头委托 | 信息丢失、效率低下 |

### 1.3 项目目标

构建一个**自动化情报聚合与帮抢协作平台**，实现：

1. 自动从多平台采集谷圈情报
2. AI 提取结构化信息
3. 用户按兴趣维度订阅，自动匹配推送
4. 帮抢请求的统一登记与处理

---

## 二、系统架构设计

### 2.1 整体架构

采用**模块化单体架构（Modular Monolith）**，分层如下：

```
┌──────────────────────────────────────────┐
│              展示层                        │
│    Streamlit（管理后台）+ Flutter（待）     │
├──────────────────────────────────────────┤
│              API 网关层                    │
│       FastAPI RESTful（20 个端点）         │
├──────────────────────────────────────────┤
│              业务服务层                    │
│  用户 · 情报 · 订阅 · 匹配 · 通知 · 帮抢   │
├──────────────────────────────────────────┤
│              自动化层                      │
│      爬虫框架 · AI 解析器 · Push 管理器     │
├──────────────────────────────────────────┤
│              数据持久层                    │
│      SQLAlchemy ORM + Alembic 迁移        │
├──────────────────────────────────────────┤
│              基础设施层                    │
│       配置 · 安全 · 异常 · 日志            │
└──────────────────────────────────────────┘
```

**选择单体而非微服务的理由**：

MVP 阶段用户量和数据量有限，微服务带来的部署复杂度远大于收益。但通过严格的目录分层和模块接口化，未来拆分为微服务只需将对应目录独立部署，架构迁移成本极低。

### 2.2 核心数据流

```
自动采集 → AI 结构化提取 → 情报入库(草稿)
    → 管理员审核发布 → 订阅匹配引擎 → 生成推送通知
    → 用户查看情报 → 提交帮抢 → 管理员处理
```

### 2.3 模块职责

| 模块 | 职责 | 设计模式 |
|------|------|----------|
| `crawler/` | 多平台数据采集 | 策略模式（BaseCrawler 抽象基类） |
| `ai/` | 文本结构化提取 | 接口隔离（兼容 OpenAI/DeepSeek） |
| `push/` | 推送通知 | 适配器模式（FCM/极光可替换） |
| `services/` | 业务逻辑 | 分层隔离（API → Service → Model） |

---

## 三、数据库设计

### 3.1 设计原则

1. **UUID 主键**：分布式友好，避免自增 ID 的遍历风险和迁移冲突
2. **JSONB 字段**：情报的图片列表等非结构化数据用 JSONB 存储，兼顾灵活性和查询性能。PostgreSQL 原生支持，开发环境 SQLite 用 JSON 类型替代
3. **双数据库兼容**：`.env` 中一行配置切换 SQLite（开发免安装）和 PostgreSQL（生产高性能）

### 3.2 核心实体关系

```
users ──┬── subscriptions      (用户订阅 IP/角色/店铺/关键词)
        ├── user_devices       (推送设备Token)
        ├── push_notifications (推送通知记录)
        ├── purchase_requests  (帮抢登记)
        └── admins             (管理员 + 细粒度权限)

intelligence_items ──┬── push_notifications
                     └── purchase_requests
```

### 3.3 表设计

| 表名 | 核心字段 | 说明 |
|------|---------|------|
| users | username, email, password_hash | 用户基础信息 |
| subscriptions | sub_type(ip/char/shop/kw), sub_value | 四种订阅维度 |
| intelligence_items | title, source, ip_name, character_name, release_time, ai_confidence | 情报核心表 |
| push_notifications | title, body, status(pending→sent→read) | 通知追踪 |
| purchase_requests | product_name, quantity, contact_info, status(pending→completed) | 帮抢状态机 |
| admins | role, can_manage_intelligence, can_manage_purchase, can_push | 细粒度权限 |

### 3.4 关键索引

```sql
-- 去重：同一来源 URL 只入库一次
CREATE UNIQUE INDEX ON intelligence_items(source, source_url);

-- 订阅匹配：按类型+值快速查找
CREATE INDEX ON subscriptions(sub_type, sub_value);

-- 情报状态筛选
CREATE INDEX ON intelligence_items(status);

-- 发售时间排序
CREATE INDEX ON intelligence_items(release_time) WHERE release_time IS NOT NULL;
```

---

## 四、核心模块设计

### 4.1 爬虫框架（策略模式）

```
BaseCrawler（抽象基类）
    ├── platform_name → str          # 平台标识
    ├── search_keywords → List[str]  # 搜索关键词
    └── fetch() → List[RawItem]      # 执行采集

BilibiliCrawler → BaseCrawler   （B站 WBI 签名）
WeiboCrawler    → BaseCrawler   （微博移动端 API）
DemoCrawler     → BaseCrawler   （MVP 模拟数据）
```

**设计理由**：新增平台只需实现 BaseCrawler 接口并在 Manager 中注册，已有机代码零修改。真实平台爬虫遇到反爬策略时，能在不影响系统其他部分的情况下独立调试和替换。

### 4.2 AI 解析

使用 DeepSeek V3 大语言模型，通过精心设计的 Prompt 将非结构化文本转为 JSON：

```
输入：微博/动态原文
    ↓
System Prompt（角色定义 + 输出格式约束）
    ↓
DeepSeek API（temperature=0.1，低随机性）
    ↓
输出：{ip_name, character_name, shop_name, 
       product_type, event_type, release_time, confidence}
```

**选择 DeepSeek 的理由**：
- 中文理解能力优于 GPT-4o-mini
- API 价格极低（¥1/百万 token）
- 兼容 OpenAI SDK，代码无需修改

**Prompt 设计要点**：
- 明确约束输出 JSON 格式
- 允许字段为 null（宁缺毋滥，减少幻觉）
- 要求置信度分数（低于 0.3 的数据不入库）

### 4.3 匹配引擎

```
新情报发布
    ↓
匹配引擎轮询所有活跃订阅
    ↓
┌──────────┬──────────┬──────────┬──────────┐
│ IP 匹配  │ 角色匹配 │ 店铺匹配 │ 关键词   │
│ 精确匹配 │ 精确匹配 │ 精确匹配 │ 模糊匹配 │
└──────────┴──────────┴──────────┴──────────┘
    ↓ (OR 逻辑，任一命中即匹配)
匹配的用户列表 → 批量创建通知
```

**设计要点**：
- 精确匹配保证准确率（IP/角色/店铺）
- 模糊匹配覆盖长尾需求（关键词出现在标题/正文中即命中）
- 去重：同一用户不重复推送
- 限频：每小时最多 3 条（防骚扰）

### 4.4 帮抢状态机

```
用户提交
    ↓
pending（待处理）
    ↓
accepted（已接单）
    ├── processing（处理中）
    │   ├── completed（已完成）
    │   └── failed（已失败）
    └── cancelled（已取消）
```

状态流转由管理员在后台逐级操作，保证每个环节可追溯。

---

## 五、权限体系设计

### 5.1 三级权限模型

| 级别 | 角色 | 权限来源 |
|------|------|----------|
| 普通用户 | User | 无后台权限 |
| 普通管理员 | Admin（可配置） | 按字段分配 |
| 超级管理员 | Admin（super_admin） | 拥有全部权限 |

### 5.2 细粒度权限字段

| 权限字段 | 控制范围 |
|----------|----------|
| can_manage_intelligence | 情报审核发布、归档 |
| can_manage_purchase | 帮抢订单处理 |
| can_push | 手动推送通知 |

超级管理员额外拥有 **管理员管理**（创建/删除管理员）和 **用户管理**。

### 5.3 设计理由

将权限从角色（Role）中解耦，以具体权限字段控制，实现：
1. 按需分配：大型团队中不同运营人员只看到自己负责的模块
2. 扩展便利：新增功能只需加一个权限字段，不影响已有管理员
3. 安全隔离：普通用户完全看不到管理功能入口

---

## 六、技术选型决策

| 决策点 | 选择 | 备选 | 选择理由 |
|--------|------|------|----------|
| 后端框架 | FastAPI | Django/Flask | 异步原生支持、自动生成 API 文档、Pydantic 类型安全 |
| 数据库 | SQLite→PostgreSQL | MySQL | 一行配置切换、JSONB 支持、UUID 原生类型 |
| ORM | SQLAlchemy 2.0 | Tortoise ORM | 生态成熟、Alembic 迁移、异步支持完善 |
| AI 模型 | DeepSeek V3 | GPT-4o-mini | 中文更强、价格更低、国内直连 |
| 后台界面 | Streamlit | React/Vue | 一人开发快速出原型、Python 全栈 |
| 爬虫架构 | 策略模式 | Scrapy | 需要 JS 渲染、平台独立部署、易扩展 |
| Push | FCM | 个推/极光 | 免费、跨平台、接口化设计可替换 |

---

## 七、扩展预留

当前架构为未来扩展预留了清晰的接入点：

| 扩展方向 | 接入方式 | 影响范围 |
|----------|---------|----------|
| 新爬虫平台 | 继承 BaseCrawler，注册到 Manager | 只新增文件 |
| 新 AI 模型 | 替换 AIParser 实现 | 只改 `ai/parser.py` |
| 新推送通道 | 实现 BasePushAdapter | 只改 `push/` |
| 新订阅维度 | 扩展 sub_type 枚举 | 改枚举定义 + 匹配引擎 |
| 社区/评论 | 新增模块 `services/community_service.py` | 新路由组，不影响已有 |
| 微服务拆分 | 各 Service 独立部署 | 模块已解耦，最小迁移成本 |

---

## 八、项目规模

| 维度 | 数据 |
|------|------|
| 源代码文件 | ~50 个 |
| API 端点 | 20 个 |
| 数据库表 | 8 张 |
| 用户界面页面 | 6 个 |
| 核心闭环 | 采集→AI解析→订阅→匹配→推送→帮抢 |
