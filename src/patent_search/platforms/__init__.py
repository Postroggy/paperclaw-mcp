"""专利搜索平台注册"""
from __future__ import annotations

from typing import Callable

from .google_patents import search_google_patents


def _norm(name: str) -> str:
    return "".join(ch for ch in (name or "").casefold() if ch.isalnum())


SEARCHERS: dict[str, Callable] = {
    _norm("GooglePatents"): search_google_patents,
    _norm("Google Patents"): search_google_patents,
    _norm("google_patents"): search_google_patents,
}


def resolve_platform(name: str) -> Callable | None:
    """解析平台名称到搜索函数"""
    return SEARCHERS.get(_norm(name))
