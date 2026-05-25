"""
日志配置
--------
使用 Python 标准库 logging，输出到控制台。
生产环境可扩展为文件日志或接入 Sentry。
"""

import logging
import sys

from app.core.config import settings


def setup_logger(name: str = "gufriend") -> logging.Logger:
    """创建并配置应用日志器"""
    logger = logging.getLogger(name)

    level = logging.DEBUG if settings.DEBUG else logging.INFO
    logger.setLevel(level)

    # 避免重复添加 handler
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


# 应用级日志实例
logger = setup_logger()
