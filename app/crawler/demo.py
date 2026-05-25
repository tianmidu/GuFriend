"""
Demo 爬虫 — DemoCrawler
-----------------------
提供模拟数据，用于 MVP 阶段测试全链路。
真实爬虫（B站/微博）需要平台登录凭证，部署时切换即可。

架构不变 — DemoCrawler 实现与 BilibiliCrawler 完全相同的 BaseCrawler 接口，
切换爬虫只需在 manager 中改一行注册代码。
"""

from datetime import datetime, timedelta, timezone
from typing import List

from app.crawler.base import BaseCrawler, RawItem

# 模拟谷圈情报数据
_SAMPLE_DATA = [
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/001",
        title="原神 芙宁娜 生日纪念徽章 即将开售",
        content="【原神官方】芙宁娜生日纪念徽章将于6月1日正式开售，限量3000枚，每人限购2枚。材质为锌合金镀金，直径58mm，售价128元。购买链接详见官方旗舰店。",
        images=["https://demo.local/img/001.jpg"],
        author="原神官方",
        published_at=datetime.now(timezone.utc) + timedelta(days=3),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/002",
        title="崩坏星穹铁道 一番赏 新品发布",
        content="崩坏星穹铁道与一番赏联动新品发布！A赏为银狼手办，B赏为丹恒立牌，C赏为星穹列车主题徽章套组。全系列共8个赏，预计7月中旬上市。",
        images=["https://demo.local/img/002.jpg"],
        author="星穹铁道情报站",
        published_at=datetime.now(timezone.utc) + timedelta(days=5),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/003",
        title="米哈游旗舰店 明日方舟 限定立牌补货通知",
        content="米哈游官方旗舰店公告：明日方舟系列限定立牌将于本周五补货！阿米娅、银灰、陈sir三款各补货500个，上次没抢到的这次要抓紧了。",
        images=["https://demo.local/img/003.jpg"],
        author="米哈游旗舰店",
        published_at=datetime.now(timezone.utc) + timedelta(days=1),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/004",
        title="初音未来 联动咖啡厅 快闪活动预告",
        content="初音未来联动主题咖啡厅将在上海、北京、广州三地同时开启！活动期间推出限定合作饮品和周边，包括限定吧唧、立牌、亚克力挂件等。活动时间：6月15日-7月15日。",
        images=["https://demo.local/img/004.jpg"],
        author="Crypton官方",
        published_at=datetime.now(timezone.utc) + timedelta(days=10),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/005",
        title="鬼灭之刃 新系列 徽章套装 预订开始",
        content="鬼灭之刃新系列「柱合会议」徽章套装开始预订！全9款，包含水柱、炎柱、虫柱等所有柱的角色徽章。单抽88元，全套792元。预计9月发货。",
        images=["https://demo.local/img/005.jpg"],
        author="Aniplex官方",
        published_at=datetime.now(timezone.utc),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/006",
        title="咒术回战 五条悟 限定手办 抽选贩卖",
        content="咒术回战 五条悟 1/7比例手办 抽选贩卖决定！全高约25cm，附替换表情和特效件。售价1680元，抽选制，6月20日公布结果。",
        images=["https://demo.local/img/006.jpg"],
        author="MAPPA官方",
        published_at=datetime.now(timezone.utc) + timedelta(days=2),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/007",
        title="原神 钟离 主题系列周边 即将发布",
        content="原神璃月角色钟离主题周边系列即将发布！包括主题立牌、徽章、挂件、鼠标垫等多款商品。全套购买赠送限定烫金收纳盒。预约开启时间待定，敬请关注。",
        images=["https://demo.local/img/007.jpg"],
        author="米哈游官方",
        published_at=datetime.now(timezone.utc) + timedelta(days=7),
    ),
    RawItem(
        platform="demo",
        source_url="https://demo.local/item/008",
        title="名侦探柯南 剧场版 纪念徽章 发售",
        content="名侦探柯南最新剧场版纪念徽章套装发售中！包含柯南、灰原哀、赤井秀一等6个角色。每个徽章独立包装，附剧场版主视觉卡。售价88元/个。",
        images=["https://demo.local/img/008.jpg"],
        author="东宝官方",
        published_at=datetime.now(timezone.utc) + timedelta(hours=12),
    ),
]


class DemoCrawler(BaseCrawler):
    """
    演示爬虫 — 返回预置的模拟数据

    用于 MVP 阶段测试完整链路（采集→AI解析→匹配→推送→帮抢）。
    接口与真实爬虫完全一致，生产环境切换只需改注册代码。
    """

    @property
    def platform_name(self) -> str:
        return "demo"

    @property
    def search_keywords(self) -> List[str]:
        return ["demo"]  # 演示模式不需要真实关键词

    async def fetch(self) -> List[RawItem]:
        """返回模拟情报数据"""
        return list(_SAMPLE_DATA)  # 每次返回副本，防止外部修改
