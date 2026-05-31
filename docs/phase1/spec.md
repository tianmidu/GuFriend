# 谷友 GuFriend Spec

## 1. 产品名称

谷友 GuFriend

## 2. 当前版本

Web MVP v0.1

## 3. 当前版本目标

构建一个 Web 版谷子情报助手，实现：

- IP管理
- 情报源管理
- 情报录入
- AI结构化解析
- 人工审核
- 情报发布
- 用户浏览
- IP关注
- 心愿单

---

## 4. 用户角色

### 游客

权限：

- 浏览公开情报
- 查看情报详情
- 查看 IP 页面

不能：

- 关注 IP
- 收藏情报
- 使用心愿单

### 普通用户

权限：

- 注册登录
- 关注 IP
- 收藏情报
- 标记心愿状态
- 查看个性化情报流

### 管理员

权限：

- 管理 IP
- 管理情报源
- 提交情报
- 使用 AI 解析
- 审核情报
- 发布情报
- 编辑情报
- 下架情报

---

## 5. 核心业务对象

### User

用户。

字段：

- id
- username
- email
- password_hash
- avatar_url
- role
- created_at
- updated_at

### IP

作品、企划、组合、角色系列等兴趣对象。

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

category 示例：

- game
- anime
- manga
- idol
- kpop
- vtuber
- other

### Source

情报来源。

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

type 示例：

- official
- ecommerce
- overseas_shop
- social_media
- proxy
- manual

platform 示例：

- weibo
- xiaohongshu
- taobao
- tmall
- amiami
- animate
- bilibili
- official_site
- other

### Intelligence

情报主表。

字段：

- id
- title
- summary
- raw_text
- source_id
- source_url
- ip_id
- product_name
- product_type
- characters
- price
- currency
- release_time
- preorder_start_time
- preorder_end_time
- sale_status
- channel
- shop_name
- image_urls
- tags
- ai_confidence
- review_status
- published_at
- created_at
- updated_at

sale_status 示例：

- unknown
- preorder
- on_sale
- restock
- sold_out
- lottery
- resale
- event_limited

review_status 示例：

- draft
- ai_parsed
- pending_review
- published
- rejected
- archived

product_type 示例：

- badge
- acrylic_stand
- card
- plush
- figure
- keychain
- postcard
- blind_box
- set
- other

### WishlistItem

用户心愿单。

字段：

- id
- user_id
- intelligence_id
- status
- note
- created_at
- updated_at

status 示例：

- want
- considering
- preordered
- bought
- ignored

### UserIPFollow

用户关注 IP。

字段：

- id
- user_id
- ip_id
- created_at

---

## 6. 核心页面

### 1. 首页

路径：

```txt
/
```

功能：

- 展示最新情报
- 支持 IP 筛选
- 支持商品类型筛选
- 支持状态筛选
- 支持搜索
- 支持跳转详情

### 2. 情报详情页

路径：

```txt
/intelligence/:id
```

功能：

- 展示商品图片
- 展示商品名
- 展示 IP
- 展示角色
- 展示价格
- 展示发售时间
- 展示购买/来源链接
- 展示 AI 摘要
- 展示标签
- 登录用户可加入心愿单

### 3. IP 页面

路径：

```txt
/ip/:id
```

功能：

- 展示 IP 信息
- 展示该 IP 下的情报
- 登录用户可关注/取消关注

### 4. 我的关注

路径：

```txt
/following
```

功能：

- 展示用户关注的 IP
- 展示关注 IP 的情报流

### 5. 心愿单

路径：

```txt
/wishlist
```

功能：

- 展示用户收藏的情报
- 按状态筛选
- 修改状态
- 删除心愿项

### 6. 登录/注册

路径：

```txt
/login
/register
```

功能：

- 用户注册
- 用户登录
- 登录状态保持

### 7. 管理后台

路径：

```txt
/admin
```

功能：

- 情报管理
- IP 管理
- 来源管理
- AI 解析
- 审核发布

---

## 7. 核心接口设计

### Auth

#### 注册

```http
POST /api/v1/auth/register
```

请求：

```json
{
  "username": "string",
  "email": "string",
  "password": "string"
}
```

响应：

```json
{
  "id": "string",
  "username": "string",
  "email": "string"
}
```

#### 登录

```http
POST /api/v1/auth/login
```

请求：

```json
{
  "email": "string",
  "password": "string"
}
```

响应：

```json
{
  "access_token": "string",
  "token_type": "bearer"
}
```

### IP

#### 获取 IP 列表

```http
GET /api/v1/ips
```

#### 创建 IP

```http
POST /api/v1/ips
```

#### 获取 IP 详情

```http
GET /api/v1/ips/{ip_id}
```

#### 关注 IP

```http
POST /api/v1/ips/{ip_id}/follow
```

#### 取消关注 IP

```http
DELETE /api/v1/ips/{ip_id}/follow
```

### Source

#### 获取来源列表

```http
GET /api/v1/sources
```

#### 创建来源

```http
POST /api/v1/sources
```

### Intelligence

#### 获取情报列表

```http
GET /api/v1/intelligence
```

查询参数：

```txt
ip_id
product_type
sale_status
keyword
page
page_size
```

#### 获取情报详情

```http
GET /api/v1/intelligence/{id}
```

#### 创建情报草稿

```http
POST /api/v1/intelligence
```

#### AI 解析情报

```http
POST /api/v1/intelligence/parse
```

请求：

```json
{
  "raw_text": "string",
  "source_url": "string",
  "image_urls": ["string"]
}
```

响应：

```json
{
  "title": "string",
  "summary": "string",
  "ip_name": "string",
  "product_name": "string",
  "product_type": "string",
  "characters": ["string"],
  "price": 0,
  "currency": "CNY",
  "release_time": "string",
  "sale_status": "preorder",
  "channel": "string",
  "shop_name": "string",
  "tags": ["string"],
  "confidence": 0.8
}
```

#### 发布情报

```http
POST /api/v1/intelligence/{id}/publish
```

#### 驳回情报

```http
POST /api/v1/intelligence/{id}/reject
```

### Wishlist

#### 获取心愿单

```http
GET /api/v1/wishlist
```

#### 添加到心愿单

```http
POST /api/v1/wishlist
```

请求：

```json
{
  "intelligence_id": "string",
  "status": "want"
}
```

#### 修改心愿状态

```http
PATCH /api/v1/wishlist/{id}
```

#### 删除心愿项

```http
DELETE /api/v1/wishlist/{id}
```

---

## 8. AI 解析规范

### 输入

AI 解析模块接收：

```json
{
  "raw_text": "原始情报文本",
  "source_url": "原始链接",
  "image_urls": ["图片链接"],
  "known_ips": ["已知IP列表"],
  "known_sources": ["已知来源列表"]
}
```

### 输出

AI 必须输出 JSON：

```json
{
  "title": "",
  "summary": "",
  "ip_name": "",
  "product_name": "",
  "product_type": "",
  "characters": [],
  "price": null,
  "currency": "",
  "release_time": null,
  "preorder_start_time": null,
  "preorder_end_time": null,
  "sale_status": "unknown",
  "channel": "",
  "shop_name": "",
  "tags": [],
  "risk_notes": [],
  "confidence": 0
}
```

### 规则

1. 不确定的信息必须填 null 或 unknown。
2. 不允许编造价格。
3. 不允许编造发售时间。
4. 不允许编造购买渠道。
5. 如果是推测，必须写入 risk_notes。
6. confidence 低于 0.7 时必须进入人工重点审核。
7. AI 输出不能直接发布，必须人工审核。

---

## 9. 审核规则

情报发布前必须检查：

- IP 是否正确
- 商品名是否正确
- 发售时间是否正确
- 价格是否正确
- 渠道是否真实
- 来源链接是否可访问
- 图片是否合适
- 是否有盗版/山寨风险
- 是否涉及未授权代购宣传
- 是否存在明显广告或诈骗风险

---

## 10. 数据状态流转

情报状态：

```txt
draft
  ↓
ai_parsed
  ↓
pending_review
  ↓
published / rejected
  ↓
archived
```

说明：

- draft：人工创建草稿
- ai_parsed：AI 已解析
- pending_review：等待人工审核
- published：已发布
- rejected：驳回
- archived：归档/下架

---

## 11. 非功能要求

### 性能

MVP 阶段要求：

- 首页情报列表 2 秒内加载。
- 情报详情 2 秒内加载。
- AI 解析可以异步处理，不要求实时秒回。

### 安全

- 密码必须加密存储。
- 管理后台必须鉴权。
- 普通用户不能访问管理接口。
- 外部链接要做风险提示。
- 用户输入要做基础过滤。

### 可维护性

- API 清晰。
- 模型清晰。
- 每个模块职责单一。
- AI prompt 独立存放。
- 不允许业务逻辑散落在前端。

### 可迁移性

- 后端 API 要适配未来小程序。
- 不依赖 Web 独有的业务逻辑。
- 用户、IP、情报、心愿单模型保持稳定。
