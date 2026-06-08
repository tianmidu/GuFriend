# 谷友 PRD 产品需求文档

版本：v0.1  
更新时间：2026-06-08  
依据：`docs/谷友项目现状审计报告.md`（2026-05-31）  
阶段：MVP / Phase 1-3 现状整合版

## 1. 产品概述

谷友是一个面向二次元谷子用户的信息服务与社区平台。产品以“谷子情报”为核心资产，围绕采集、整理、发布、订阅、通知、社区讨论形成闭环。

当前产品不以交易履约为主，不再保留帮抢入口；核心目标是先建立稳定的信息聚合和用户订阅关系，再逐步扩展社区、导购、商业化能力。

## 2. 背景与问题

谷子用户通常关注多个 IP、角色、店铺和平台。商品发售、预售、补货、抽选、再版等信息存在明显的分散性和时效性。

用户面临的问题：

- 信息源多且分散，需要频繁切换平台。
- 商品窗口期短，错过发售或补货后成本明显上升。
- 关注对象细颗粒度高，普通平台推荐难以准确覆盖。
- 同好内容散落在社交平台，晒单、攻略和购买决策无法和情报沉淀在一起。

平台侧机会：

- 谷子消费具有强兴趣驱动和强复购特征。
- IP、角色、店铺、关键词天然适合订阅模型。
- 情报准确性与及时性可以成为社区和商业化的入口。

## 3. 产品目标

### 3.1 MVP 目标

- 建立可运行的情报采集、审核、发布链路。
- 支持用户按兴趣订阅并接收匹配通知。
- 支持基础圈子社区，让用户围绕情报和谷子内容发帖。
- 建立后台权限和治理能力。

### 3.2 非目标

当前阶段暂不做：

- 帮抢、代拍、交易担保等履约型交易服务。
- 评论、回复、点赞、收藏、私信等完整社交互动。
- 大规模商家入驻和订单系统。
- 复杂推荐算法和广告投放系统。

## 4. 用户角色

### 普通用户

核心诉求：

- 浏览最新谷子情报。
- 订阅自己关注的 IP、角色、店铺、关键词。
- 接收匹配通知，减少错过发售或补货的风险。
- 在圈子中发帖分享开箱、晒谷、痛包、Cos 等内容。

### 情报管理员

核心诉求：

- 管理爬虫和情报草稿。
- 手动录入情报。
- 在爬虫失败时通过 AmiAmi HTML 导入兜底。
- 审核、发布、归档情报。

### 社区管理员

核心诉求：

- 创建和管理圈子。
- 查看全量帖子。
- 封禁违规帖子，保持社区内容质量。

### 超级管理员

核心诉求：

- 管理管理员账号。
- 管理用户。
- 分配情报和社区权限。

## 5. 核心业务流程

### 5.1 情报发布流程

```text
爬虫采集 / 手动录入 / AmiAmi HTML 导入
-> 生成草稿
-> 管理员审核
-> 发布情报
-> 订阅匹配
-> 生成通知
-> 用户查看
```

关键状态：

```text
draft       草稿
published   已发布
archived    已归档
```

关键时间：

```text
created_at     草稿入库时间
published_at   首次发布时间
archived_at    归档时间
```

### 5.2 用户订阅流程

```text
用户登录
-> 创建订阅条件
-> 平台发布情报
-> 系统按订阅条件匹配
-> 生成站内通知/推送通知
-> 用户查看通知
```

订阅类型包括但不限于：

- IP
- 角色
- 店铺
- 关键词

### 5.3 社区发帖流程

```text
管理员创建圈子
-> 用户进入圈子
-> 用户选择帖子类型并发布内容
-> 内容出现在公开 Feed
-> 社区管理员查看和治理
```

当前帖子类型：

```text
unboxing   开箱
showcase   晒谷
itabag     痛包
cos        Cos
```

## 6. 功能需求

### 6.1 账号与认证

已存在接口：

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
GET  /api/v1/users/me
GET  /api/v1/users/me/permissions
PATCH /api/v1/users/me
```

需求：

- 支持用户注册、登录、刷新令牌。
- 支持查看和修改个人信息。
- 支持查看自身权限。

验收标准：

- 未登录用户不能访问需要登录的接口。
- 普通用户不能访问管理后台能力。
- 权限返回结果与后台配置一致。

### 6.2 情报浏览

已存在接口：

```text
GET /api/v1/intelligence/
GET /api/v1/intelligence/{item_id}
```

需求：

- 用户可浏览已发布情报。
- 后台可查看草稿、已发布、已归档情报。
- 情报列表支持排序。

排序字段：

```text
created_at
release_time
source
```

验收标准：

- 普通用户默认不应看到未发布草稿。
- 列表排序结果稳定。
- 情报详情展示完整字段，包括来源、发售时间、图片、状态与关键时间。

### 6.3 情报录入与导入

已存在接口：

```text
POST /api/v1/intelligence/
POST /api/v1/intelligence/import/amiami-html
PATCH /api/v1/intelligence/{item_id}
```

需求：

- 情报管理员可手动创建情报草稿。
- 情报管理员可粘贴 AmiAmi 商品页 HTML 并导入为草稿。
- 情报管理员可修改状态，实现发布和归档。

验收标准：

- 手动录入默认保存为草稿。
- AmiAmi HTML 导入至少能提取标题、链接、图片等基础信息。
- 情报从草稿首次发布时写入 `published_at`。
- 情报归档时写入 `archived_at`。

### 6.4 爬虫管理

已存在接口：

```text
GET    /api/v1/crawlers/
PATCH  /api/v1/crawlers/{crawler_name}
POST   /api/v1/crawlers/{crawler_name}/run
POST   /api/v1/crawlers/{crawler_name}/run-background
POST   /api/v1/crawlers/{crawler_name}/stop
GET    /api/v1/crawlers/keywords
POST   /api/v1/crawlers/keywords
DELETE /api/v1/crawlers/keywords/{keyword_id}
GET    /api/v1/crawlers/logs/recent
DELETE /api/v1/crawlers/logs
```

需求：

- 后台可查看爬虫配置。
- 后台可启停爬虫任务。
- 后台可管理爬虫关键词。
- 后台可查看和清理爬虫日志。

验收标准：

- 定时爬虫默认不随服务启动自动开始。
- 手动运行爬虫可返回执行结果或后台任务状态。
- 关键词增删对后续爬虫任务生效。

### 6.5 订阅管理

已存在接口：

```text
GET    /api/v1/subscriptions/
POST   /api/v1/subscriptions/
PATCH  /api/v1/subscriptions/{sub_id}
DELETE /api/v1/subscriptions/{sub_id}
```

需求：

- 用户可创建订阅。
- 用户可查看自己的订阅。
- 用户可启停或修改订阅。
- 用户可删除订阅。

验收标准：

- 用户只能管理自己的订阅。
- 失效订阅不参与后续通知匹配。
- 订阅时间范围生效时，匹配逻辑应考虑 `time_start` 与 `time_end`。

### 6.6 通知中心

已存在接口：

```text
GET   /api/v1/notifications/
PATCH /api/v1/notifications/{notification_id}/read
```

需求：

- 用户可查看自己的通知。
- 用户可标记通知为已读。
- 情报发布后自动触发订阅匹配并生成通知。

验收标准：

- 用户只能看到自己的通知。
- 通知与触发情报建立关联。
- 标记已读后状态持久化。

### 6.7 社区圈子与帖子

已存在接口：

```text
GET   /api/v1/community/circles
POST  /api/v1/community/circles
GET   /api/v1/community/posts
PATCH /api/v1/community/posts/{post_id}/ban
POST  /api/v1/community/posts
GET   /api/v1/community/circles/{circle_id}/posts
```

需求：

- 所有登录用户可查看圈子和公开帖子。
- 普通用户可在已有圈子内发帖。
- 社区管理员可创建圈子。
- 社区管理员可查看全量帖子并封禁帖子。

验收标准：

- 普通用户不能创建圈子。
- 普通用户不能封禁帖子。
- 被封禁帖子不应出现在普通用户 Feed 中。
- 发帖必须绑定有效圈子。

### 6.8 管理员管理

已存在接口：

```text
GET    /api/v1/admin/admins
POST   /api/v1/admin/admins
DELETE /api/v1/admin/admins/{admin_id}
GET    /api/v1/admin/users
```

需求：

- 超级管理员可创建管理员。
- 超级管理员可删除管理员。
- 超级管理员可查看用户列表。
- 管理员账号可配置情报和社区权限。

验收标准：

- 非超级管理员不能创建或删除管理员。
- `admin` 权限不能由普通管理员自行获得。
- 权限变更后用户端展示和接口鉴权一致。

## 7. 后台页面需求

入口：

```bash
streamlit run app/admin/app.py
```

页面权限：

```text
用户中心        登录用户
情报管理        intel 权限
社区管理        community 权限
管理员管理      admin 权限
用户管理        admin 权限
```

### 用户中心

包含：

- 情报浏览
- 社区
- 我的订阅
- 我的通知

### 情报管理

包含：

- 情报列表
- 手动录入
- AmiAmi HTML 导入
- 发布/归档操作
- 情报时间展示

### 社区管理

包含：

- 创建圈子
- 查看全量帖子
- 封禁帖子

## 8. 数据模型摘要

### 情报

核心表：`intelligence_items`

核心字段：

- `title`
- `description`
- `images`
- `source`
- `source_url`
- `event_type`
- `ip_name`
- `character_name`
- `shop_name`
- `product_type`
- `release_time`
- `ai_parsed`
- `ai_confidence`
- `status`
- `published_at`
- `archived_at`

### 社区

核心表：

- `circles`
- `posts`

### 订阅与通知

核心表：

- `subscriptions`
- `push_notifications`

### 管理员

核心表：

- `admins`

## 9. 优先级规划

### P0：稳定当前闭环

- 确保情报创建、发布、归档稳定。
- 确保订阅匹配与通知生成稳定。
- 确保普通用户和管理员权限隔离。
- 确保社区发帖和封禁逻辑稳定。

### P1：提升情报质量

- 强化爬虫失败后的兜底导入体验。
- 增加情报去重能力。
- 增加 AI 解析字段校验和置信度策略。
- 增加来源可信度和人工审核标记。

### P2：提升用户留存

- 增强通知可读性。
- 优化订阅创建体验。
- 增加情报与社区内容的关联展示。
- 为高频 IP、角色、店铺建立聚合页。

### P3：商业化探索

- 品牌/店铺合作情报位。
- 高级订阅能力。
- 导购跳转与佣金模式。
- 数据洞察与趋势榜单。

## 10. 风险与约束

- 爬虫稳定性受目标平台反爬、验证码、页面结构变化影响。
- 外部平台内容采集需要关注平台规则与合规边界。
- 推送能力依赖 Firebase 等第三方服务配置。
- Streamlit 适合 MVP 和后台验证，面向大规模 C 端用户时需要独立前端。
- 当前未保留交易履约能力，商业化不应过早绑定帮抢或代拍场景。

## 11. 成功指标建议

产品验证阶段可关注：

- 日新增情报数
- 情报发布时效
- AI 解析成功率
- 订阅创建率
- 情报通知点击率
- 通知匹配准确率
- 发帖用户占比
- 圈子内容发布频次
- 次日/7 日留存

