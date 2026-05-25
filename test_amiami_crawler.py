"""
AmiAmi 爬虫测试
===============
运行：.venv\Scripts\python test_amiami_crawler.py
"""
import asyncio
import sys

sys.path.insert(0, ".")
from app.crawler.amiami import AmiamiCrawler


async def main():
    print("=" * 50)
    print("AmiAmi 爬虫测试")
    print("=" * 50)

    crawler = AmiamiCrawler()
    print(f"关键词: {crawler.search_keywords}")

    try:
        items = await crawler.fetch()
    except Exception as e:
        print(f"\n采集失败: {e}")
        import traceback
        traceback.print_exc()
        return

    print(f"\n共 {len(items)} 条:")
    for i, item in enumerate(items[:5]):
        print(f"\n--- {i+1} ---")
        print(f"  标题: {item.title[:70]}")
        print(f"  内容: {item.content[:100]}")
        print(f"  图片: {len(item.images)}张")
        print(f"  链接: {item.source_url}")
        print(f"  时间: {item.published_at}")

    if len(items) == 0:
        print("\n无数据。")

asyncio.run(main())
