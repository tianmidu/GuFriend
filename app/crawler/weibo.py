"""
微博爬虫 — WeiboCrawler
-----------------------
通过微博移动端搜索 API 采集谷圈相关微博。
无需登录，使用 JSON API（比 HTML 解析更稳定）。
"""

import asyncio
import json
import re
from datetime import datetime, timedelta, timezone
from typing import List
from urllib.parse import quote

import httpx

from app.crawler.base import BaseCrawler, RawItem
from app.utils.logger import logger


class WeiboCrawler(BaseCrawler):
    """
    微博移动端搜索爬虫

    工作原理：
    1. 对每个搜索关键词调用 m.weibo.cn 的搜索 API
    2. API 返回 JSON，直接提取微博内容、图片、时间
    3. 去重后返回 RawItem 列表

    限制：
    - 仅采集公开微博
    - 每次请求获取约 10 条
    - 过于频繁会被限流（当前不设置高频采集）
    """

    # 谷圈相关搜索关键词
    KEYWORDS = [
        "谷子 发售",
        "周边 预售",
        "徽章 开订",
        "立牌 补货",
        "一番赏 新品",
        "谷圈 上新",
        "动漫周边 限定",
    ]

    # 移动端搜索 API
    SEARCH_URL = "https://m.weibo.cn/api/container/getIndex"

    # 请求头 — 模拟正常手机浏览器
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "Version/16.0 Mobile/15E148 Safari/604.1"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": "https://m.weibo.cn/",
    }

    def __init__(self, timeout: int = 15, max_retries: int = 2):
        self.timeout = timeout
        self.max_retries = max_retries

    @property
    def platform_name(self) -> str:
        return "weibo"

    @property
    def search_keywords(self) -> List[str]:
        return self.KEYWORDS

    async def fetch(self) -> List[RawItem]:
        """执行采集 — 遍历关键词，合并结果"""
        all_items: List[RawItem] = []

        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers=self.HEADERS,
            follow_redirects=True,
        ) as client:
            # 第一步：访问主页获取 Cookie（微博 API 需要）
            try:
                await client.get("https://m.weibo.cn/")
                logger.info("[微博] Cookie 初始化完成")
            except Exception:
                pass  # 获取 Cookie 失败不中断，继续尝试搜索

            for keyword in self.KEYWORDS:
                try:
                    items = await self._search_keyword(client, keyword)
                    all_items.extend(items)
                    logger.info(f"[微博] 关键词「{keyword}」采集到 {len(items)} 条")
                except Exception as e:
                    logger.warning(f"[微博] 关键词「{keyword}」采集失败: {e}")
                    continue

                # 关键词之间短暂休眠，防止限流
                await asyncio.sleep(1.5)

        # 去重 — 按 source_url
        seen_urls = set()
        unique_items = []
        for item in all_items:
            if item.source_url not in seen_urls:
                seen_urls.add(item.source_url)
                unique_items.append(item)

        logger.info(f"[微博] 总共采集 {len(all_items)} 条，去重后 {len(unique_items)} 条")
        return unique_items

    async def _search_keyword(
        self, client: httpx.AsyncClient, keyword: str
    ) -> List[RawItem]:
        """
        搜索单个关键词

        API 参数说明：
        - containerid: 搜索容器 ID，100103type=1&q=关键词 的 URL 编码
        - page_type: searchall（综合搜索）
        """
        # 构造 containerid
        inner = f"100103type=1&q={keyword}"
        params = {
            "containerid": quote(inner),
            "page_type": "searchall",
        }

        for attempt in range(self.max_retries + 1):
            try:
                resp = await client.get(self.SEARCH_URL, params=params)
                resp.raise_for_status()

                # 微博的响应可能不是标准 UTF-8，手动处理编码
                try:
                    data = resp.json()
                except Exception:
                    # 尝试用 GBK 解码
                    content = resp.content.decode("gbk", errors="replace")
                    data = json.loads(content)

                if data.get("ok") != 1:
                    logger.warning(f"[微博] API 返回 ok≠1")
                    return []

                return self._parse_response(data, keyword)

            except httpx.TimeoutException:
                if attempt < self.max_retries:
                    await asyncio.sleep(2)
                else:
                    raise
            except Exception:
                if attempt < self.max_retries:
                    await asyncio.sleep(2)
                else:
                    raise

        return []

    def _parse_response(self, data: dict, keyword: str) -> List[RawItem]:
        """
        解析 API 响应，提取微博列表

        API 返回结构：
        data.cards[] → {
            card_type: 9 (微博), 11 (用户), 等等
            mblog: { id, created_at, text, user, pics, ... }
        }
        """
        items = []
        cards = data.get("data", {}).get("cards", [])

        for card in cards:
            # card_type=9 才是微博内容
            if card.get("card_type") != 9:
                continue

            mblog = card.get("mblog")
            if not mblog:
                continue

            # 提取基本信息
            text = self._clean_html(mblog.get("text", ""))
            # 过滤 — 只保留内容较长的微博（排除纯转发）
            if len(text) < 20:
                continue

            # 发布时间
            created_at = mblog.get("created_at", "")
            published_at = self._parse_time(created_at)

            # 图片
            images = []
            for pic in mblog.get("pics", []) or []:
                # 使用中等尺寸图片
                url = pic.get("url") or pic.get("large", {}).get("url", "")
                if url:
                    images.append(url)

            # 作者
            author = mblog.get("user", {}).get("screen_name", "")

            # 微博ID
            weibo_id = mblog.get("id", "")
            source_url = f"https://m.weibo.cn/detail/{weibo_id}" if weibo_id else ""

            # 标题 — 去HTML标签后取前50字
            raw_text = self._clean_html(mblog.get("raw_text", "") or text)
            title = raw_text[:50] if len(raw_text) > 50 else raw_text

            items.append(RawItem(
                platform="weibo",
                source_url=source_url,
                title=title,
                content=text,
                images=images,
                author=author,
                published_at=published_at,
            ))

        return items

    @staticmethod
    def _clean_html(text: str) -> str:
        """去除 HTML 标签和空格"""
        if not text:
            return ""
        # 去除 <...> 标签
        text = re.sub(r"<[^>]+>", "", text)
        # 去除多余空白
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def _parse_time(time_str: str) -> datetime | None:
        """
        解析微博时间格式：
        - "1分钟前" / "10分钟前"
        - "1小时前" / "3小时前"
        - "昨天 10:30"
        - "05-10"
        - "2023-05-10"
        """
        now = datetime.now(timezone.utc)

        if not time_str:
            return None

        try:
            if "分钟前" in time_str:
                minutes = int(re.search(r"(\d+)", time_str).group(1))
                return now - timedelta(minutes=minutes)
            elif "小时前" in time_str:
                hours = int(re.search(r"(\d+)", time_str).group(1))
                return now - timedelta(hours=hours)
            elif "昨天" in time_str:
                return now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
            elif re.match(r"^\d{2}-\d{2}$", time_str):
                # "05-10" 格式
                month, day = time_str.split("-")
                return datetime(now.year, int(month), int(day), tzinfo=timezone.utc)
            elif re.match(r"^\d{4}-\d{2}-\d{2}", time_str):
                # "2023-05-10" 格式
                return datetime.strptime(time_str[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except Exception:
            pass

        return now  # 解析失败默认当前时间
