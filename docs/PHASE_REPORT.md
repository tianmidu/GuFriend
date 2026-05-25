# 谷友（GuFriend）— 阶段报告

> **更新日期**：2026-05-21

---

## 总体进度

| 阶段 | 内容 | 状态 | 完成日期 |
|------|------|------|----------|
| P0 | 项目骨架 | ✅ | 2026-05-19 |
| P1 | 用户系统 | ✅ | 2026-05-19 |
| P2 | 情报管道（爬虫/AI/后台） | ✅ | 2026-05-19 |
| P3 | 订阅与推送 | ✅ | 2026-05-19 |
| P4 | 帮抢系统 | ✅ | 2026-05-19 |
| P5 | AmiAmi 爬虫 | ✅ | 2026-05-20 |
| P6 | 前后端分离 | ✅ | 2026-05-21 |

**整体进度**：100%

---

## 最近完成（2026-05-20 ~ 2026-05-21）

### AmiAmi 真实爬虫
- Playwright + Chrome 绕过 Cloudflare
- 搜索 → 列表提取 → 详情页提取
- 头模式：Cloudflare 检测 headless → 开发用 `headless=False`
- 提取：标题 / 价格(JPY) / 发售日期 / 图片 / 状态

### 爬虫管理系统
- `crawler_configs` 表：开关 + 运行间隔(分钟)
- `crawler_manager`：每次运行前查开关，失败时告警管理员
- 定时调度：`scheduler/tasks.py`，后端启动时自动运行
- 爬虫管理嵌入情报管理页面（第二个标签）

### 用户系统增强
- 订阅加时间范围（`time_start` / `time_end`），多用户取并集
- 用户侧边栏：显示邮箱、注册时间、修改密码
- 普通用户社区标签（预留）
- 帮抢取消（pending 状态可取消）

### 前后端分离
- `admin/api_client.py`：统一 HTTP 调用层
- 所有视图页面通过 API 调用，不再直接操作数据库
- 仅管理员检查 + 爬虫管理保留本地查询

### 删除的文件
- `admin/views/crawler_mgmt.py`（合并到 intelligence.py）
- 6 个测试探测脚本（test_amiami*.py, test_crawler.py 等）

---

## 当前架构

```
Streamlit 前端 (8501)
  → api_client.py (HTTP)
    → FastAPI 后端 (8080)
      → 数据库 (gufriend.db)

独立模块：爬虫(Playwright) / AI(DeepSeek) / 定时调度
```

## 数据库（10 张表）

| 表 | 说明 |
|----|------|
| users | 用户 |
| subscriptions | 订阅（含 time_start/time_end） |
| intelligence_items | 情报 |
| push_notifications | 通知 |
| purchase_requests | 帮抢 |
| user_devices | 设备 |
| admins | 管理员（细粒度权限） |
| crawler_configs | 爬虫开关+间隔 |
| crawl_logs | 采集日志 |

---

## 文档体系

```
docs/
├── PROJECT_ANALYSIS.md
├── ARCHITECTURE.md
├── ROADMAP.md
├── AI_RULES.md
├── DATABASE.md
├── API.md
├── PHASE_REPORT.md       ← 本文件
├── ERROR_LOG.md           ← 14 条常见错误+检查清单
├── DESIGN_DOC.md          ← 给老师看的系统设计文档
├── TUTORIAL.md            ← 教学文档（进行中）
├── CODE_GUIDE.md          ← 代码结构指南
├── DEPLOY.md              ← 部署指南
├── PPT_OUTLINE.md         ← 答辩大纲
├── 新手入门-系统是怎么跑起来的.md
├── 零基础学架构-从文件夹看懂项目设计.md
├── SYSTEM_ARCHITECTURE.md
├── system-design/         ← 模块化设计文档（12 个文件）
├── data-flows/            ← 数据流教学文档
└── convert_to_pdf.py      ← MD→PDF 工具
```
