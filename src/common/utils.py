"""公共工具函数"""

from __future__ import annotations

import re


def normalize_whitespace(text: str) -> str:
    """规范化空白字符，将连续空白字符替换为单个空格"""
    if not text:
        return ""
    return " ".join(text.split())


def norm_platform(name: str) -> str:
    """规范化平台名称，用于去重和比较"""
    return "".join(ch for ch in (name or "").casefold() if ch.isalnum())
