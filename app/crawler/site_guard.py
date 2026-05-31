"""Helpers for recognizing anti-bot and temporary error pages."""

from dataclasses import dataclass


class SiteBlockedError(RuntimeError):
    """Raised when a target site returns a non-content guard page."""

    def __init__(self, message: str, reason: str):
        self.reason = reason
        super().__init__(message)


@dataclass(frozen=True)
class BlockingPage:
    reason: str
    message: str


BLOCKING_PATTERNS: tuple[BlockingPage, ...] = (
    BlockingPage(
        reason="human_verification_required",
        message="AmiAmi 触发真人验证，请稍后重试，或改用手动导入情报。",
    ),
    BlockingPage(
        reason="site_system_error",
        message="AmiAmi 返回系统错误页，可能是站点防护、访问频率过高或临时故障。请稍后重试，或改用手动导入情报。",
    ),
)

HUMAN_VERIFICATION_MARKERS = (
    "performing security verification",
    "verify you are human",
    "cloudflare",
)

SITE_SYSTEM_ERROR_MARKERS = (
    "system error occurred",
    "please try again a little later",
    "back to home",
)


def detect_blocking_text(text: str | None) -> BlockingPage | None:
    """Return a structured reason when page text is not usable content."""
    normalized = (text or "").casefold()
    if any(marker in normalized for marker in HUMAN_VERIFICATION_MARKERS):
        return BLOCKING_PATTERNS[0]
    if any(marker in normalized for marker in SITE_SYSTEM_ERROR_MARKERS):
        return BLOCKING_PATTERNS[1]
    return None


async def assert_not_blocked(page) -> None:
    """Inspect a Playwright page and raise a readable error for guard pages."""
    try:
        text = await page.locator("body").inner_text(timeout=3000)
    except Exception:
        text = ""

    blocking = detect_blocking_text(text)
    if blocking:
        raise SiteBlockedError(blocking.message, blocking.reason)


def install_playwright_guard() -> None:
    """Patch Playwright Page.goto so crawler code detects guard pages early.

    This keeps individual crawlers simple and prevents a guard page from being
    mistaken for a normal product/search page until a later selector timeout.
    """
    try:
        from playwright.async_api import Page
    except Exception:
        return

    if getattr(Page.goto, "_gufriend_guarded", False):
        return

    original_goto = Page.goto

    async def guarded_goto(self, *args, **kwargs):
        result = await original_goto(self, *args, **kwargs)
        await assert_not_blocked(self)
        return result

    guarded_goto._gufriend_guarded = True
    Page.goto = guarded_goto


install_playwright_guard()
