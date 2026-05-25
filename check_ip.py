"""检查代理 IP"""
import asyncio, sys
sys.path.insert(0, ".")

from app.core.config import settings
from playwright.async_api import async_playwright

async def main():
    proxy = settings.CRAWLER_PROXY
    print(f"代理设置: {proxy or '未配置（直连）'}")
    print("测试1: 不走代理（直连）")

    async with async_playwright() as p:
        # 测试直连
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        try:
            await page.goto("https://www.amiami.com/eng/", timeout=20000)
            print(f"直连成功: {page.url}")
        except Exception as e:
            print(f"直连失败: {e}")
        await browser.close()

        # 测试代理
        if proxy:
            print(f"\n测试2: 走代理 {proxy}")
            args = [f"--proxy-server={proxy}"]
            browser2 = await p.chromium.launch(headless=False, args=args)
            page2 = await browser2.new_page()
            try:
                await page2.goto("https://www.amiami.com/eng/", timeout=20000)
                print(f"代理成功: {page2.url}")
            except Exception as e:
                print(f"代理失败: {e}")
            await browser2.close()

asyncio.run(main())
