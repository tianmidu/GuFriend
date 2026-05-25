"""
AmiAmi 爬虫 — AmiamiCrawler
----------------------------
使用 Playwright 真实浏览器绕过 Cloudflare 防护。
提取规则配置化：EXTRACTION_RULES 集中管理，网站改版只改这里。
"""

import asyncio
import re
from datetime import datetime, timezone
from urllib.parse import quote_plus

from app.core.config import settings
from typing import List

from app.crawler.base import BaseCrawler, RawItem
from app.utils.logger import logger

# ============================================================
# 提取规则（网站改版时只改这里，不动 fetch() 逻辑）
# ============================================================
EXTRACTION_RULES = {
    "list_page": {
        "card_selector": ".newly-added-items__item",  # 商品卡片
        "title": {"selector": "img[title]", "attr": "title"},
        "link": {"selector": "a[href*='/detail/']", "attr": "href"},
        "thumbnail": {"selector": "img[src*='product/main']", "attr": "src"},
    },
    "detail_page": {
        "full_title": {"selector": "meta[property='og:title']", "attr": "content"},
        "price": {"regex": r"([\d,]+)\s*JPY"},
        "release_date": {"regex": r"Release\s*Date[:\s]*([A-Z][a-z]+[\s-]*[A-Z]*[a-z]*-?\d{4})"},
        "main_image": {"selector": "meta[property='og:image']", "attr": "content"},
        "detail_images": {
            "selector": "img[src*='product/review']",
            "attr": "src",
            "multiple": True,
        },
        "status": {"regex": r"(Pre-order|Back-order|In Stock|Order Closed|Sold Out)"},
    },
}

BASE_URL = "https://www.amiami.com"
SEARCH_URL = f"{BASE_URL}/eng/search/list/"

class AmiamiCrawler(BaseCrawler):
    """
    AmiAmi 爬虫

    流程：
    1. 对每个关键词调用搜索 API
    2. 从搜索结果列表提取商品卡片（标题 + 链接 + 缩略图）
    3. 逐个访问详情页提取完整信息（价格 + 日期 + 大图）
    4. 按发布时间过滤，返回 RawItem 列表
    """

    KEYWORDS = [
        "Azur Lane",
        "Genshin",
        "Hatsune Miku",
        "Evangelion",
        "Demon Slayer",
        "Jujutsu Kaisen",
        "Hololive",
    ]

    def __init__(self, time_start=None, time_end=None, headless_mode=True, max_detail_per_keyword: int | None = None):
        self.time_start = time_start
        self.time_end = time_end
        self.headless_mode = headless_mode  # AmiAmi 检测 headless，默认 True 但需 False
        self.max_detail_per_keyword = max_detail_per_keyword or settings.AMIAMI_MAX_DETAIL_PER_KEYWORD

    @property
    def platform_name(self) -> str:
        return "amiami"

    @property
    def search_keywords(self) -> List[str]:
        return self.KEYWORDS

    async def fetch(self) -> List[RawItem]:
        """执行采集"""
        all_items: List[RawItem] = []

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.error("[AmiAmi] Playwright 未安装")
            return []

        async with async_playwright() as p:
            # AmiAmi + Cloudflare 检测 headless → 开发阶段用有头模式
            # 代理：从 settings.CRAWLER_PROXY 读取，走日本 IP
            launch_args = ["--disable-blink-features=AutomationControlled"]
            if settings.CRAWLER_PROXY:
                launch_args.append(f"--proxy-server={settings.CRAWLER_PROXY}")

            browser = await p.chromium.launch(
                headless=self.headless_mode,
                args=launch_args,
            )
            ctx = await browser.new_context(
                viewport={"width": 1280, "height": 900},
                locale="en-US",
                timezone_id="Asia/Tokyo",
            )
            page = await ctx.new_page()
            await page.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
            )

            try:
                for keyword in self.KEYWORDS:
                    try:
                        items = await self._search_and_extract(page, keyword)
                        all_items.extend(items)
                        logger.info(f"[AmiAmi] 关键词「{keyword}」获取 {len(items)} 条")
                    except Exception as e:
                        logger.warning(f"[AmiAmi] 关键词「{keyword}」失败: {e}")
                    await asyncio.sleep(2)
            finally:
                await browser.close()

        # 去重
        seen = set()
        unique = []
        for item in all_items:
            if item.source_url not in seen:
                seen.add(item.source_url)
                unique.append(item)

        logger.info(f"[AmiAmi] 共 {len(all_items)} 条，去重后 {len(unique)} 条")
        return unique

    async def _search_and_extract(self, page, keyword: str) -> List[RawItem]:
        """搜索关键词，提取列表页 + 详情页数据"""
        url = f"{SEARCH_URL}?s_keywords={quote_plus(keyword)}&pagecnt=1"
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # 检查是否被拦
        title = await page.title()
        if "blocked" in title.lower() or "attention" in title.lower():
            raise RuntimeError(f"AmiAmi 访问被拦截: {title}")

        # 从列表页提取基础信息
        cards = await page.evaluate("""() => {
            const cards = document.querySelectorAll('.newly-added-items__item');
            return [...cards].slice(0, 20).map(c => {
                const t = c.querySelector('img[title]');
                const l = c.querySelector('a[href*="/detail/"]');
                const img = c.querySelector('img[src*="product/main"]');
                return {
                    title: t ? t.getAttribute('title') : '',
                    link: l ? l.getAttribute('href') : '',
                    thumb: img ? img.getAttribute('src') : '',
                };
            });
        }""")

        logger.info(f"[AmiAmi] 列表页找到 {len(cards)} 张卡片")
        if not cards:
            return []

        items = []
        limit = max(1, self.max_detail_per_keyword)
        for idx, card in enumerate(cards[:limit]):
            detail_url = f"{BASE_URL}{card['link']}" if card["link"].startswith("/") else card["link"]
            if not detail_url.startswith("http"):
                continue

            try:
                detail = await self._extract_detail(page, detail_url, card)
                if detail:
                    items.append(detail)
                    logger.info(f"[AmiAmi] ({idx+1}/{limit}) 详情提取成功: {detail.title[:40]}")
                else:
                    logger.warning(f"[AmiAmi] ({idx+1}/{limit}) 详情提取为空: {detail_url}")
                await asyncio.sleep(1)  # 详情页间隔
            except Exception as e:
                logger.warning(f"[AmiAmi] ({idx+1}/{limit}) 详情页失败 {detail_url}: {e}")
                continue

        return items

    async def _extract_detail(self, page, url: str, card: dict) -> RawItem | None:
        """提取单个商品详情页"""
        await page.goto(url, timeout=20000, wait_until="domcontentloaded")
        await page.wait_for_timeout(2000)

        # 用 JS 一次性提取所有字段
        data = await page.evaluate("""() => {
            const body = document.body.innerText;
            const result = {};

            const metaTitle = document.querySelector('meta[property="og:title"]');
            result.full_title = metaTitle ? metaTitle.getAttribute('content') : '';

            const priceMatch = body.match(/([\\d,]+)\\s*JPY/);
            result.price = priceMatch ? priceMatch[1].replace(/,/g, '') : '';

            const dateMatch = body.match(/Release\\s*Date[:\\s]*([A-Z][a-z]+[\\s-]*[A-Z]*[a-z]*-?\\d{4})/i);
            result.release_date = dateMatch ? dateMatch[0].replace('Release Date:', '').trim() : '';

            const metaImg = document.querySelector('meta[property="og:image"]');
            result.main_image = metaImg ? metaImg.getAttribute('content') : '';

            result.detail_images = [...document.querySelectorAll('img[src*="product/review"]')]
                .slice(0, 5)
                .map(i => i.getAttribute('src'));

            const statusMatch = body.match(/(Pre-order|Back-order|In Stock|Order Closed|Sold Out)/i);
            result.status = statusMatch ? statusMatch[1] : '';

            return result;
        }""")

        if not data.get("full_title"):
            logger.warning(f"[AmiAmi] 详情页标题为空: {url}")
            return None
        if data.get("price"):
            logger.debug(f"[AmiAmi] 提取到价格: {data['price']} JPY")

        # 解析发售日期
        published_at = None
        if data.get("release_date"):
            published_at = self._parse_date(data["release_date"])

        # 组装图片列表（主图 + 详情图）
        images = []
        if data.get("main_image"):
            images.append(data["main_image"])
        images.extend(data.get("detail_images", []))

        # 组装标题（去状态后缀）
        title = data["full_title"]
        title = re.sub(r"\(Pre-order\)", "", title).strip()

        # 组装正文（价格 + 日期 + 状态）
        content_parts = []
        if data.get("price"):
            content_parts.append(f"Price: {data['price']} JPY")
        if data.get("release_date"):
            content_parts.append(f"Release: {data['release_date']}")
        if data.get("status"):
            content_parts.append(f"Status: {data['status']}")

        return RawItem(
            platform="amiami",
            source_url=url,
            title=title,
            content=". ".join(content_parts),
            images=images,
            author="AmiAmi",
            published_at=published_at,
        )

    @staticmethod
    def _parse_date(date_str: str) -> datetime | None:
        """解析 AmiAmi 日期格式：'Feb-2027'、'late Aug-2026'"""
        date_str = date_str.strip().replace("late ", "").replace("early ", "").replace("mid ", "")
        try:
            return datetime.strptime(date_str, "%b-%Y").replace(tzinfo=timezone.utc)
        except ValueError:
            return None
