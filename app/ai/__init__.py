"""
AI 解析模块 — 使用大语言模型从文本中提取结构化情报

用法：
    from app.ai.parser import AIParser

    parser = AIParser()
    parsed = await parser.parse_batch(raw_items)
    # parsed: List[ParsedIntelligence]
"""
from app.ai.parser import AIParser, ParsedIntelligence

__all__ = ["AIParser", "ParsedIntelligence"]
