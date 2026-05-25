# 谷友（GuFriend）— 架构设计

> **文档类型**：架构决策记录（ADR）
> **更新日期**：2026-05-19

---

## 1. 架构风格

**模块化单体架构（Modular Monolith）**

选择理由：
- MVP阶段不需要微服务的部署复杂度
- 但模块边界要清晰，以便未来拆分
- 目录结构强制执行模块边界

---

## 2. 分层架构

```
┌──────────────────────────────┐
│    API 层 (FastAPI Router)   │  ← 参数校验、认证、响应格式化
├──────────────────────────────┤
│    Service 层 (业务逻辑)      │  ← 核心业务、事务管理
├──────────────────────────────┤
│    Model 层 (SQLAlchemy)     │  ← 数据库映射
├──────────────────────────────┤
│    Core 层 (基础设施)         │  ← 配置、数据库连接、安全
└──────────────────────────────┘
```

**调用规则**：API → Service → Model。禁止跨层调用。

---

## 3. 模块边界

```
                    ┌──────────┐
                    │ scheduler│ (定时触发)
                    └────┬─────┘
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                 ▼
   ┌─────────┐    ┌──────────┐    ┌─────────────┐
   │ crawler │───▶│ ai/parser│    │push/manager │
   └─────────┘    └────┬─────┘    └──────▲──────┘
                       │                 │
                       ▼                 │
              ┌─────────────────┐       │
              │intelligence_    │       │
              │service          │───────┘
              └────────┬────────┘
                       │
                       ▼
              ┌─────────────────┐
              │ matching_service│◀── subscription_service
              └────────┬────────┘
                       │
                       ▼
              ┌─────────────────┐
              │notification_    │
              │service          │
              └────────┬────────┘
                       │
                       ▼
              ┌─────────────────┐
              │  push/manager   │
              └─────────────────┘
```

---

## 4. 关键设计决策

### 4.1 爬虫架构：策略模式

```python
# crawler/base.py — 抽象基类
class BaseCrawler(ABC):
    @abstractmethod
    async def fetch(self, since: datetime) -> List[RawItem]:
        """获取指定时间后的新内容"""
        ...

    @abstractmethod
    def platform_name(self) -> str:
        """平台名称：weibo/taobao/bilibili"""
        ...
```

每个平台一个文件，在 `manager.py` 中注册。新增平台只需新建文件 + 注册。

### 4.2 AI解析：接口化

```python
# ai/parser.py
class AIParser:
    async def parse(self, raw_items: List[RawItem]) -> List[ParsedIntelligence]:
        """批量解析原始采集数据"""
        ...

class ParsedIntelligence:
    title: str
    ip_name: Optional[str]
    character_name: Optional[str]
    shop_name: Optional[str]
    product_type: Optional[str]
    event_type: str
    release_time: Optional[datetime]
    confidence: float
```

未来切换AI模型只需替换 `AIParser` 实现。

### 4.3 Push模块：适配器模式

```python
# push/base.py
class BasePushAdapter(ABC):
    @abstractmethod
    async def send(self, token: str, title: str, body: str, data: dict) -> bool:
        ...

# push/fcm.py
class FCMPushAdapter(BasePushAdapter):
    ...
```

未来切换推送服务商（如极光推送）只需新增适配器。

### 4.4 匹配引擎：订阅者模式

```
新情报入库 → 事件触发 → matching_service.match(intelligence)
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
              ip订阅匹配      角色订阅匹配      关键词匹配
                    │               │               │
                    └───────────────┼───────────────┘
                                    ▼
                            匹配用户集合 → Push
```

---

## 5. 数据流（核心链路）

```mermaid
sequenceDiagram
    participant SCH as Scheduler
    participant CR as Crawler
    participant AI as AI Parser
    participant IS as IntelligenceService
    participant MS as MatchingService
    participant NS as NotificationService
    participant FCM as FCM
    participant User as 用户

    SCH->>CR: 触发采集任务
    CR->>CR: 爬取微博
    CR->>AI: 原始文本
    AI->>AI: 结构化提取
    AI->>IS: ParsedIntelligence
    IS->>IS: 去重 + 入库
    IS->>MS: 新情报事件
    MS->>MS: 查询匹配订阅
    MS->>NS: 匹配用户列表
    NS->>FCM: 批量推送
    FCM->>User: Push通知
```

---

## 6. 扩展点设计

| 扩展点 | 方式 | 示例 |
|--------|------|------|
| 新爬虫平台 | 实现 BaseCrawler | `crawler/xiaohongshu.py` |
| 新AI模型 | 替换 AIParser 实现 | 切换到本地微调模型 |
| 新Push通道 | 实现 BasePushAdapter | `push/jpush.py` |
| 新订阅维度 | 扩展 sub_type ENUM | 新增 `product_type` 维度 |
| 新业务模块 | 新建 Service + Router | `services/community_service.py` |

---

## 7. 技术债务跟踪

| 项目 | 当前 | 未来 |
|------|------|------|
| 后台框架 | Streamlit | React/Vue SPA |
| 消息队列 | 同步处理 | Redis Queue / Celery |
| 缓存 | 无 | Redis |
| 日志/监控 | print/手动 | Sentry + Grafana |
| 部署 | 手动 | Docker + CI/CD |
| 测试 | 手动测试 | pytest + CI |
