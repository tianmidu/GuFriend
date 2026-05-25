"""检查代理 IP"""
import asyncio, sys
sys.path.insert(0, ".")

from app.core.config import settings
from playwright.async_api import async_playwright

async def main():
    proxy = settings.CRAWLER_PROXY
    print(f"代理设置: {proxy or '未配置'}")

    async with async_playwright() as p:
        args = ["--disable-blink-features=AutomationControlled"]
        if proxy:
            args.append(f"--proxy-server={proxy}")

        browser = await p.chromium.launch(headless=True, args=args)
        page = await browser.new_page()
        await page.goto("https://ipinfo.io/json", timeout=15000)
        text = await page.evaluate("() => document.body.innerText")
        print(f"当前 IP 信息:\n{text}")
        await browser.close()

asyncio.run(main())
