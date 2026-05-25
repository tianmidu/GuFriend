"""
B站爬虫 — BilibiliCrawler
-------------------------
通过 Bilibili 公开搜索 API 采集谷圈相关动态。
无需登录，API 返回 JSON，比微博更稳定。
"""

import asyncio
from datetime import datetime, timezone
from typing import List

import httpx

from app.crawler.base import BaseCrawler, RawItem
from app.crawler.bilibili_sign import sign_params
from app.utils.logger import logger


class BilibiliCrawler(BaseCrawler):
    """
    B站搜索爬虫

    工作原理：
    1. 对每个关键词调用 B站公开搜索 API
    2. 搜索类型 = dynamic（动态），获取用户发布的动态内容
    3. API 返回 JSON，提取文本、图片、时间、作者

    API 文档参考：https://github.com/SocialSisterYi/bilibili-API-collect
    """

    # 谷圈相关搜索关键词
    KEYWORDS = [
        "谷子 周边",
        "动漫周边 预售",
        "一番赏 新品",
        "徽章 开订",
        "立牌 补货",
        "谷圈 上新",
    ]

    SEARCH_URL = "https://api.bilibili.com/x/web-interface/wbi/search/type"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        "Referer": "https://www.bilibili.com/",
        "Accept": "application/json, text/plain, */*",
    }

    def __init__(self, timeout: int = 15, max_retries: int = 2):
        self.timeout = timeout
        self.max_retries = max_retries

    @property
    def platform_name(self) -> str:
        return "bilibili"

    @property
    def search_keywords(self) -> List[str]:
        return self.KEYWORDS

    async def fetch(self) -> List[RawItem]:
        """执行采集 — 遍历关键词"""
        all_items: List[RawItem] = []

        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers=self.HEADERS,
            follow_redirects=True,
        ) as client:
            for keyword in self.KEYWORDS:
                try:
                    items = await self._search_keyword(client, keyword)
                    all_items.extend(items)
                    logger.info(f"[B站] 关键词「{keyword}」采集到 {len(items)} 条")
                except Exception as e:
                    logger.warning(f"[B站] 关键词「{keyword}」采集失败: {e}")
                    continue

                # 防止请求过快
                await asyncio.sleep(1)

        # 去重 — 按 source_url
        seen_urls = set()
        unique_items = []
        for item in all_items:
            if item.source_url not in seen_urls:
                seen_urls.add(item.source_url)
                unique_items.append(item)

        logger.info(f"[B站] 总共采集 {len(all_items)} 条，去重后 {len(unique_items)} 条")
        return unique_items

    async def _search_keyword(
        self, client: httpx.AsyncClient, keyword: str
    ) -> List[RawItem]:
        """
        搜索单个关键词

        B站搜索 API：
        - search_type=dynamic 搜索用户动态
        - page=1 第一页（约20条）
        """
        params = sign_params({
            "search_type": "dynamic",
            "keyword": keyword,
            "page": "1",
        })

        for attempt in range(self.max_retries + 1):
            try:
                resp = await client.get(self.SEARCH_URL, params=params)
                resp.raise_for_status()
                data = resp.json()

                if data.get("code") != 0:
                    logger.warning(f"[B站] API 返回 code={data.get('code')}: {data.get('message')}")
                    return []

                return self._parse_response(data, keyword)

            except httpx.TimeoutException:
                if attempt < self.max_retries:
                    logger.info(f"[B站] 超时重试 ({attempt + 1}/{self.max_retries})")
                    await asyncio.sleep(2)
                else:
                    raise
            except Exception as e:
                if attempt < self.max_retries:
                    logger.info(f"[B站] 错误重试 ({attempt + 1}/{self.max_retries}): {e}")
                    await asyncio.sleep(2)
                else:
                    raise

        return []

    def _parse_response(self, data: dict, keyword: str) -> List[RawItem]:
        """
        解析 B站搜索响应，提取动态列表

        API 返回结构（简化）：
        {
          "code": 0,
          "data": {
            "result": [
              {
                "type": "dynamic",
                "dynamic_id_str": "123456",
                "author": "UP主名",
                "mid": 12345,
                "description": "动态文本",
                "pubdate": 1700000000,
                "pictures": [{"img_src": "https://..."}],
                ...
              }
            ]
          }
        }
        """
        items = []
        results = data.get("data", {}).get("result", [])

        for result in results:
            # 只处理动态类型
            if result.get("type") != "dynamic":
                continue

            # 文本内容
            text = result.get("description", "") or ""
            # 过滤 — 至少20字的内容
            if len(text) < 20:
                continue

            # 动态ID 和 URL
            dynamic_id = result.get("dynamic_id_str", "")
            source_url = f"https://t.bilibili.com/{dynamic_id}" if dynamic_id else ""

            # 发布时间
            pubdate = result.get("pubdate", 0)
            published_at = (
                datetime.fromtimestamp(pubdate, tz=timezone.utc)
                if pubdate > 0
                else None
            )

            # 图片
            images = []
            for pic in result.get("pictures", []) or []:
                img_url = pic.get("img_src", "")
                if img_url:
                    images.append(img_url)

            # 作者
            author = result.get("author", "")

            # 标题 — 取前50字
            title = text[:50] if len(text) > 50 else text

            items.append(RawItem(
                platform="bilibili",
                source_url=source_url,
                title=title,
                content=text,
                images=images,
                author=author,
                published_at=published_at,
            ))

        return items

    async def validate(self, item: RawItem) -> bool:
        """B站特有校验 — 至少包含一个谷圈相关词"""
        if not await super().validate(item):
            return False

        # 确保内容包含谷圈相关关键词
        text = item.content + item.title
        related_terms = ["谷", "周边", "徽章", "立牌", "一番赏", "限定", "发售", "补货", "开订", "上新"]
        has_related = any(term in text for term in related_terms)
        return has_related
