"""
AI 情报解析器
-------------
使用 DeepSeek（兼容 OpenAI API）将原始采集数据解析为结构化情报。

设计要点：
- 统一接口：parse_batch() 批量解析 → List[ParsedIntelligence]
- 未来切模型：改 config 中 AI_BASE_URL 和 AI_MODEL 即可
- 错误处理：单条解析失败不中断整批
"""

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional

from openai import AsyncOpenAI

from app.ai.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from app.core.config import settings
from app.domain.crawler import RawItem
from app.utils.logger import logger


@dataclass
class ParsedIntelligence:
    """AI 解析结果 — 从原始文本提取的结构化数据"""
    title: str
    ip_name: str | None = None
    character_name: str | None = None
    shop_name: str | None = None
    product_type: str | None = None
    event_type: str = "other"
    release_time: datetime | None = None
    confidence: float = 0.0

    # 来源信息（从 RawItem 继承）
    platform: str = ""
    source_url: str = ""
    images: List[str] = None
    author: str = ""

    def __post_init__(self):
        if self.images is None:
            self.images = []


class AIParser:
    """
    AI 解析器

    用法：
        parser = AIParser()
        results = await parser.parse_batch(raw_items)
        # results: List[ParsedIntelligence]
    """

    def __init__(self):
        # DeepSeek API 兼容 OpenAI SDK，只需改 base_url
        self.client = AsyncOpenAI(
            api_key=settings.AI_API_KEY,
            base_url=settings.AI_BASE_URL,
        )
        self.model = settings.AI_MODEL

    async def parse_batch(self, items: List[RawItem]) -> List[ParsedIntelligence]:
        """
        批量解析原始数据
        逐条调用 AI，单条失败不影响其他
        """
        results = []
        for i, item in enumerate(items):
            try:
                result = await self._parse_one(item)
                results.append(result)
                logger.info(f"[AI解析] ({i+1}/{len(items)}) {result.title[:40]}... 置信度={result.confidence}")
            except Exception as e:
                logger.warning(f"[AI解析] ({i+1}/{len(items)}) 失败: {e}")
                # 解析失败的数据也保留，标记低置信度
                results.append(ParsedIntelligence(
                    title=item.title,
                    platform=item.platform,
                    source_url=item.source_url,
                    images=item.images,
                    author=item.author,
                    confidence=0.0,
                ))

        # 统计
        high_conf = sum(1 for r in results if r.confidence >= 0.7)
        logger.info(f"[AI解析] 完成 {len(results)} 条，高置信度 {high_conf} 条")
        return results

    async def _parse_one(self, item: RawItem) -> ParsedIntelligence:
        """解析单条原始数据"""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        user_prompt = USER_PROMPT_TEMPLATE.format(
            today_date=today,
            platform=item.platform,
            author=item.author,
            published_at=item.published_at.strftime("%Y-%m-%d %H:%M") if item.published_at else "未知",
            title=item.title,
            content=item.content,
        )

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,  # 低温度，提高输出稳定性
            max_tokens=500,
        )

        raw_output = response.choices[0].message.content.strip()

        # 清理 AI 可能输出的 markdown 代码块标记
        raw_output = re.sub(r"^```(?:json)?\s*", "", raw_output)
        raw_output = re.sub(r"\s*```$", "", raw_output)

        data = json.loads(raw_output)

        # 构建解析结果
        return ParsedIntelligence(
            title=data.get("title", item.title),
            ip_name=data.get("ip_name"),
            character_name=data.get("character_name"),
            shop_name=data.get("shop_name"),
            product_type=data.get("product_type"),
            event_type=data.get("event_type", "other"),
            release_time=self._parse_datetime(data.get("release_time")),
            confidence=float(data.get("confidence", 0.5)),
            platform=item.platform,
            source_url=item.source_url,
            images=item.images,
            author=item.author,
        )

    @staticmethod
    def _parse_datetime(time_str: str | None) -> datetime | None:
        """解析时间字符串为 datetime 对象"""
        if not time_str:
            return None
        try:
            # 尝试多种格式
            for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"]:
                try:
                    return datetime.strptime(time_str, fmt).replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
        except Exception:
            pass
        return None
