# 谷友（GuFriend）— 数据库设计

> **文档类型**：数据库详细设计
> **更新日期**：2026-05-19
> **关联文档**：[PROJECT_ANALYSIS.md](./PROJECT_ANALYSIS.md) 第5章

---

## 1. 数据库选型

**开发环境：SQLite**（通过 aiosqlite 异步驱动）
**生产环境：PostgreSQL 15+**（通过 asyncpg 异步驱动）

双模式切换：只需修改 `.env` 中的 `DATABASE_URL` 一行配置。

---

## 2. 表清单（8张表，已创建）

| 表名 | 中文 | 所属模块 | 状态 |
|------|------|---------|------|
| users | 用户表 | 用户系统 | ✅ 已创建 |
| subscriptions | 订阅表 | 订阅系统 | ✅ 已创建 |
| intelligence_items | 情报表 | 情报系统 | ✅ 已创建 |
| user_devices | 用户设备表 | Push系统 | ✅ 已创建 |
| push_notifications | 推送记录表 | Push系统 | ✅ 已创建 |
| purchase_requests | 帮抢登记表 | 帮抢系统 | ✅ 已创建 |
| admins | 管理员表 | 用户系统 | ✅ 已创建 |
| crawl_logs | 采集日志表 | 采集系统 | ✅ 已创建 |

---

## 3. 迁移管理

- 工具：**Alembic**
- 初始迁移：`e3814bd8284d_init_tables.py`
- 当前版本：`e3814bd8284d` (head)

### 常用命令

```bash
# 生成新迁移（模型变更后）
.venv/Scripts/alembic revision --autogenerate -m "描述"

# 执行迁移到最新版本
.venv/Scripts/alembic upgrade head

# 回退一个版本
.venv/Scripts/alembic downgrade -1

# 查看迁移历史
.venv/Scripts/alembic history
```

---

## 4. 关键索引（已自动创建）

- `ix_users_email` — 用户邮箱查询
- `ix_users_username` — 用户名查询
- `ix_subscriptions_user_id` — 用户订阅列表
- `ix_intelligence_items_status` — 情报状态筛选
- `ix_intelligence_items_ip_name` — IP名匹配
- `ix_intelligence_items_character_name` — 角色名匹配
- `ix_purchase_requests_status` — 帮抢状态筛选
- `ix_purchase_requests_user_id` — 用户帮抢列表
- `ix_push_notifications_user_id` — 用户推送列表
- `ix_user_devices_user_id` — 用户设备列表

> 生产环境切 PostgreSQL 后，需补充去重索引和复合索引（见 PROJECT_ANALYSIS.md 5.3 节）。

---

## 5. 数据生命周期

| 数据类型 | 保留策略 |
|---------|---------|
| 情报 | 发布后30天自动归档（status=archived） |
| 推送记录 | 保留90天，之后清理 |
| 采集日志 | 保留30天 |
| 用户数据 | 长期保留 |
