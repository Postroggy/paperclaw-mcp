"""专利搜索平台注册"""

from __future__ import annotations

from typing import Callable

from src.common.utils import norm_platform

from .google_patents import search_google_patents
from .lens_org import search_lens_patents

SEARCHERS: dict[str, Callable] = {
    norm_platform("GooglePatents"): search_google_patents,
    norm_platform("Google Patents"): search_google_patents,
    norm_platform("google_patents"): search_google_patents,
    norm_platform("LENS"): search_lens_patents,
    norm_platform("Lens"): search_lens_patents,
    norm_platform("lens"): search_lens_patents,
    norm_platform("lens_org"): search_lens_patents,
}


def resolve_platform(name: str) -> Callable | None:
    """解析平台名称到搜索函数"""
    return SEARCHERS.get(norm_platform(name))
