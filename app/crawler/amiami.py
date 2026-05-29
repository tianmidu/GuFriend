"""AmiAmi crawler.

The site sometimes returns human-verification pages or temporary "System Error"
pages. This crawler detects both states, waits/retries where useful, and raises
clear errors instead of silently returning empty results.
"""

from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from urllib.parse import quote_plus

from app.core.config import settings
from app.crawler.base import BaseCrawler, RawItem
from app.domain.crawler import CrawlerRunResult
from app.utils.logger import logger

BASE_URL = "https://www.amiami.com"
SEARCH_URL = f"{BASE_URL}/eng/search/list/"

LIST_CARD_SELECTOR = ".newly-added-items__item"
DETAIL_TITLE_SELECTOR = "meta[property='og:title']"

VERIFICATION_PATTERNS = [
    "verify you are human",
    "checking your browser",
    "just a moment",
    "attention required",
    "cloudflare",
    "captcha",
    "access denied",
    "blocked",
]

SITE_ERROR_PATTERNS = [
    "system error occurred",
    "please try again a little later",
    "back to home",
]


class AmiamiCrawler(BaseCrawler):
    """Crawler implementation for AmiAmi."""

    KEYWORDS = [
        "Azur Lane",
        "Genshin",
        "Hatsune Miku",
        "Evangelion",
        "Demon Slayer",
        "Jujutsu Kaisen",
        "Hololive",
    ]

    def __init__(
        self,
        time_start=None,
        time_end=None,
        headless_mode=True,
        max_detail_per_keyword: int | None = None,
    ):
        self.time_start = time_start
        self.time_end = time_end
        self.headless_mode = headless_mode
        self.max_detail_per_keyword = (
            max_detail_per_keyword or settings.AMIAMI_MAX_DETAIL_PER_KEYWORD
        )
        self._search_keywords = list(self.KEYWORDS)

    @property
    def platform_name(self) -> str:
        return "amiami"

    @property
    def search_keywords(self) -> List[str]:
        return list(self._search_keywords)

    def set_search_keywords(self, keywords: list[str]) -> None:
        """Set runtime keywords from active user subscriptions."""
        cleaned: list[str] = []
        seen: set[str] = set()
        for keyword in keywords:
            value = str(keyword).strip()
            key = value.casefold()
            if value and key not in seen:
                seen.add(key)
                cleaned.append(value)
        self._search_keywords = cleaned

    async def fetch(self) -> List[RawItem]:
        """Run one collection pass."""
        collected: List[RawItem] = []

        async def collect_batch(items: list[RawItem]) -> None:
            collected.extend(items)

        await self.fetch_batches(10**9, collect_batch)
        return collected

    async def fetch_batches(self, batch_size: int, on_batch, should_stop=None) -> CrawlerRunResult:
        """Run collection and emit validated unique items in batches."""
        failures: list[str] = []
        seen: set[str] = set()
        buffer: list[RawItem] = []
        items_found = 0

        try:
            from playwright.async_api import async_playwright
        except ImportError:
            raise RuntimeError(
                "Playwright is not installed. Run: python -m playwright install chromium"
            )

        async with async_playwright() as p:
            launch_args = ["--disable-blink-features=AutomationControlled"]
            if settings.CRAWLER_PROXY:
                launch_args.append(f"--proxy-server={settings.CRAWLER_PROXY}")

            user_data_dir = Path(settings.AMIAMI_USER_DATA_DIR)
            user_data_dir.mkdir(parents=True, exist_ok=True)
            lock_file = user_data_dir / "SingletonLock"
            if lock_file.exists():
                logger.warning(
                    "[AmiAmi] browser profile lock exists; close old Chromium windows "
                    "if launch fails"
                )
            ctx = await p.chromium.launch_persistent_context(
                user_data_dir=str(user_data_dir),
                headless=self.headless_mode,
                args=launch_args,
                viewport={"width": 1280, "height": 900},
                locale="en-US",
                timezone_id="Asia/Tokyo",
            )
            await ctx.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
            )

            try:
                for keyword in self.search_keywords:
                    if should_stop and should_stop():
                        logger.info("[AmiAmi] stop requested before next keyword")
                        break
                    page = await ctx.new_page()
                    try:
                        items = await self._search_and_extract(page, keyword, should_stop)
                        for item in items:
                            if should_stop and should_stop():
                                logger.info("[AmiAmi] stop requested while processing items")
                                break
                            if item.source_url in seen:
                                continue
                            seen.add(item.source_url)
                            items_found += 1
                            if not await self.validate(item):
                                continue
                            buffer.append(item)
                            if len(buffer) >= batch_size:
                                await on_batch(list(buffer))
                                buffer.clear()
                        logger.info(f"[AmiAmi] keyword={keyword} items={len(items)}")
                    except Exception as e:
                        if self._is_browser_closed_error(e):
                            raise RuntimeError(
                                "AmiAmi browser page/context was closed while crawling. "
                                "Do not close the Chromium window during human verification; "
                                "if you did not close it, Chromium likely crashed or the profile is locked."
                            ) from e
                        failures.append(f"{keyword}: {e}")
                        logger.warning(f"[AmiAmi] keyword={keyword} failed: {e}")
                    finally:
                        if not page.is_closed():
                            await page.close()
                    if should_stop and should_stop():
                        break
                    await asyncio.sleep(2)
            finally:
                await ctx.close()

        if buffer:
            await on_batch(list(buffer))
            buffer.clear()

        if not items_found and failures:
            raise RuntimeError("AmiAmi all keywords failed: " + "; ".join(failures[:3]))

        logger.info(f"[AmiAmi] fetched_unique={items_found}")
        return CrawlerRunResult(
            platform=self.platform_name,
            items_found=items_found,
            valid_items=[],
        )

    async def _search_and_extract(self, page, keyword: str, should_stop=None) -> List[RawItem]:
        """Search a keyword and extract product detail pages."""
        url = f"{SEARCH_URL}?s_keywords={quote_plus(keyword)}&pagecnt=1"
        await self._goto_until_ready(
            page, url, LIST_CARD_SELECTOR, f"search {keyword}", should_stop
        )
        if should_stop and should_stop():
            return []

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

        logger.info(f"[AmiAmi] keyword={keyword} cards={len(cards)}")
        if not cards:
            state = await self._page_state(page)
            raise RuntimeError(
                "AmiAmi search page had no product cards. "
                f"title={state['title']}; url={state['url']}; body={state['body'][:180]}"
            )

        items = []
        detail_failures: list[str] = []
        limit = max(1, self.max_detail_per_keyword)
        for idx, card in enumerate(cards[:limit]):
            if should_stop and should_stop():
                logger.info("[AmiAmi] stop requested before next detail page")
                break
            detail_url = (
                f"{BASE_URL}{card['link']}"
                if card["link"].startswith("/")
                else card["link"]
            )
            if not detail_url.startswith("http"):
                continue

            try:
                detail = await self._extract_detail(page, detail_url)
                items.append(detail)
                logger.info(f"[AmiAmi] detail {idx + 1}/{limit}: {detail.title[:40]}")
                await asyncio.sleep(1)
            except Exception as e:
                detail_failures.append(str(e))
                logger.warning(f"[AmiAmi] detail failed {detail_url}: {e}")

        if not items and detail_failures:
            raise RuntimeError(
                "AmiAmi product list loaded, but all detail pages failed: "
                + "; ".join(detail_failures[:3])
            )
        return items

    async def _extract_detail(self, page, url: str) -> RawItem:
        """Extract one product detail page."""
        await self._goto_until_ready(page, url, DETAIL_TITLE_SELECTOR, f"detail {url}")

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
            state = await self._page_state(page)
            raise RuntimeError(
                "AmiAmi detail title is empty. "
                f"title={state['title']}; url={state['url']}; body={state['body'][:180]}"
            )

        title = re.sub(r"\(Pre-order\)", "", data["full_title"]).strip()
        images = []
        if data.get("main_image"):
            images.append(data["main_image"])
        images.extend(data.get("detail_images", []))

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
            published_at=self._parse_date(data["release_date"]) if data.get("release_date") else None,
        )

    async def _goto_until_ready(
        self,
        page,
        url: str,
        expected_selector: str,
        context: str,
        should_stop=None,
    ) -> None:
        """Navigate and retry when AmiAmi returns temporary system pages."""
        last_error = ""
        retries = max(1, settings.AMIAMI_PAGE_RETRY)
        for attempt in range(1, retries + 1):
            await page.goto(url, timeout=30000, wait_until="domcontentloaded")
            try:
                await self._wait_for_page_ready(page, expected_selector, context, should_stop)
                return
            except RuntimeError as e:
                last_error = str(e)
                state = await self._page_state(page)
                if not self._is_site_error_state(state) or attempt == retries:
                    raise
                logger.warning(
                    f"[AmiAmi] {context} site error, retry {attempt}/{retries}: {last_error}"
                )
                await page.wait_for_timeout(3000 * attempt)

        raise RuntimeError(last_error or f"AmiAmi {context} failed")

    async def _wait_for_page_ready(self, page, expected_selector: str, context: str, should_stop=None) -> None:
        """Wait until verification is solved and expected content appears."""
        deadline = asyncio.get_running_loop().time() + settings.AMIAMI_VERIFY_WAIT_SECONDS

        while True:
            if should_stop and should_stop():
                return
            state = await self._page_state(page)
            if await page.locator(expected_selector).count() > 0:
                return

            if self._is_site_error_state(state):
                raise RuntimeError(
                    "AmiAmi target site returned temporary System Error. "
                    f"context={context}; title={state['title']}; url={state['url']}"
                )

            verification = self._is_verification_state(state)
            now = asyncio.get_running_loop().time()

            if verification and self.headless_mode:
                raise RuntimeError(
                    "AmiAmi requires human verification, but crawler is headless. "
                    f"context={context}; title={state['title']}; url={state['url']}"
                )

            if now >= deadline:
                if verification:
                    raise RuntimeError(
                        "AmiAmi human verification was not completed in time. "
                        f"wait_seconds={settings.AMIAMI_VERIFY_WAIT_SECONDS}; "
                        f"context={context}; title={state['title']}; url={state['url']}"
                    )
                raise RuntimeError(
                    "AmiAmi expected content did not appear. "
                    f"context={context}; title={state['title']}; "
                    f"url={state['url']}; body={state['body'][:180]}"
                )

            if verification:
                logger.warning(f"[AmiAmi] {context} human verification detected; waiting")
            await page.wait_for_timeout(3000)

    async def _page_state(self, page) -> dict:
        """Return compact page state for diagnostics."""
        title = await page.title()
        body = await page.evaluate(
            "() => document.body ? document.body.innerText.slice(0, 1000) : ''"
        )
        return {
            "title": title or "",
            "url": page.url,
            "body": body or "",
        }

    @staticmethod
    def _is_verification_state(state: dict) -> bool:
        text = f"{state.get('title', '')}\n{state.get('body', '')}".lower()
        return any(pattern in text for pattern in VERIFICATION_PATTERNS)

    @staticmethod
    def _is_site_error_state(state: dict) -> bool:
        text = f"{state.get('title', '')}\n{state.get('body', '')}".lower()
        return any(pattern in text for pattern in SITE_ERROR_PATTERNS)

    @staticmethod
    def _is_browser_closed_error(error: Exception) -> bool:
        text = str(error).lower()
        return (
            "target page, context or browser has been closed" in text
            or "connection closed while reading from the driver" in text
            or "browser has been closed" in text
        )

    @staticmethod
    def _parse_date(date_str: str) -> datetime | None:
        """Parse AmiAmi release date such as 'Feb-2027' or 'late Aug-2026'."""
        normalized = (
            date_str.strip()
            .replace("late ", "")
            .replace("early ", "")
            .replace("mid ", "")
        )
        try:
            return datetime.strptime(normalized, "%b-%Y").replace(tzinfo=timezone.utc)
        except ValueError:
            return None

    @staticmethod
    def _dedupe(items: List[RawItem]) -> List[RawItem]:
        unique = []
        seen = set()
        for item in items:
            if item.source_url not in seen:
                seen.add(item.source_url)
                unique.append(item)
        logger.info(f"[AmiAmi] fetched={len(items)} unique={len(unique)}")
        return unique
