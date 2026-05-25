"""
B站 WBI 签名工具
---------------
B站从 2023 年起对大部分 API 要求 WBI 签名。
此模块负责获取签名密钥并计算 w_rid。

签名流程：
1. 从 nav 接口获取 img_key 和 sub_key
2. 拼接后按映射表重排得到 mixin_key
3. 请求时：query_string + mixin_key → md5 → w_rid
"""

import hashlib
import time
from functools import lru_cache
from typing import Dict
from urllib.parse import urlencode, urlparse

import httpx

from app.utils.logger import logger

# WBI 混音密钥映射表（固定值，来自 B站前端）
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3,
    45, 35, 27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39,
    12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40, 61, 26, 17,
    0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63,
    57, 62, 11, 36, 20, 52, 44, 34,
]


@lru_cache(maxsize=1)
def _get_cached_mixin_key() -> str:
    """获取 mixin_key（缓存在内存中，避免每次请求都调 nav 接口）"""
    return _fetch_mixin_key_sync()


def _fetch_mixin_key_sync() -> str:
    """同步获取 mixin_key"""
    try:
        with httpx.Client(timeout=10) as client:
            resp = client.get(
                "https://api.bilibili.com/x/web-interface/nav",
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Referer": "https://www.bilibili.com/",
                },
            )
            data = resp.json()
            wbi_img = data.get("data", {}).get("wbi_img", {})

            img_url = wbi_img.get("img_url", "")
            sub_url = wbi_img.get("sub_url", "")

            if not img_url or not sub_url:
                logger.warning("[B站签名] 无法获取 WBI 密钥，使用空密钥")
                return ""

            # 从 URL 中提取文件名（不含扩展名）
            img_key = img_url.rsplit("/", 1)[-1].split(".")[0]
            sub_key = sub_url.rsplit("/", 1)[-1].split(".")[0]

            # 拼接 + 映射表重排
            raw_key = img_key + sub_key
            mixin_key = "".join(raw_key[i] for i in MIXIN_KEY_ENC_TAB if i < len(raw_key))
            return mixin_key[:32]  # 实际使用时取前32位

    except Exception as e:
        logger.warning(f"[B站签名] 获取 mixin_key 失败: {e}")
        return ""


def sign_params(params: Dict[str, str]) -> Dict[str, str]:
    """
    对请求参数进行 WBI 签名

    返回添加了 w_rid 和 wts 的新参数字典
    """
    mixin_key = _get_cached_mixin_key()

    if not mixin_key:
        # 无法签名，直接返回原参数（某些 API 可能不需要签名）
        return params

    # 添加时间戳
    params["wts"] = str(int(time.time()))

    # 按 key 排序参数
    sorted_params = sorted(params.items(), key=lambda x: x[0])
    query_string = urlencode(sorted_params)

    # 计算签名：md5(query_string + mixin_key)
    sign_str = query_string + mixin_key
    w_rid = hashlib.md5(sign_str.encode()).hexdigest()

    params["w_rid"] = w_rid
    return params


# mixin_key 采用懒加载 — 首次调用 sign_params() 时自动获取并缓存
