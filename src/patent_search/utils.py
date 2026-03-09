"""专利搜索工具函数"""

from __future__ import annotations

import re

from src.common.utils import norm_platform, normalize_whitespace


def title_fingerprint(title: str) -> str:
    """生成标题指纹，用于模糊匹配去重"""
    if not title:
        return ""
    # 转小写，移除标点和空格
    cleaned = re.sub(r"[^\w]", "", title.lower())
    return cleaned


def extract_patent_number(url: str) -> str:
    """从 URL 中提取专利号"""
    if not url:
        return ""
    # Google Patents URL 格式: https://patents.google.com/patent/US1234567/en
    match = re.search(r"/patent/([^/]+)", url)
    if match:
        return match.group(1)
    return ""


__all__ = [
    "normalize_whitespace",
    "norm_platform",
    "title_fingerprint",
    "extract_patent_number",
]
