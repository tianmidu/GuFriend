"""
爬虫抽象基类
-----------
所有平台爬虫必须继承此基类，实现统一接口。
新增平台（淘宝/B站/小红书）只需新建文件 + 继承 + 注册到 Manager。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List


@dataclass
class RawItem:
    """
    原始采集数据 — 爬虫产出的统一数据结构
    后续由 AI Parser 解析为 IntelligenceItem
    """
    platform: str  # 平台标识：weibo/taobao/bilibili
    source_url: str  # 原始链接
    title: str  # 标题（正文截取前50字符）
    content: str  # 正文/描述
    images: List[str] = field(default_factory=list)  # 图片URL列表
    author: str = ""  # 发布者名称
    published_at: datetime | None = None  # 发布时间


class BaseCrawler(ABC):
    """
    爬虫抽象基类
    所有平台爬虫必须实现以下三个方法：
    - platform_name: 平台标识
    - search_keywords: 搜索关键词列表
    - fetch: 执行采集，返回原始数据列表
    """

    @property
    @abstractmethod
    def platform_name(self) -> str:
        """返回平台标识，例如 'weibo'"""
        ...

    @property
    @abstractmethod
    def search_keywords(self) -> List[str]:
        """
        返回搜索关键词列表
        每个平台可以根据自身特点定义不同的搜索词
        例如微博可以用谷圈相关话题词
        """
        ...

    @abstractmethod
    async def fetch(self) -> List[RawItem]:
        """
        执行一次采集，返回原始数据列表

        子类需要实现：
        1. 发送 HTTP 请求
        2. 解析响应数据
        3. 构造 RawItem 列表
        4. 处理异常（超时、格式变化等）
        """
        ...

    async def validate(self, item: RawItem) -> bool:
        """
        基本校验 — 子类可重写添加平台特定规则
        返回 False 的数据会被丢弃
        """
        if not item.content or len(item.content) < 10:
            return False
        if not item.source_url:
            return False
        return True
