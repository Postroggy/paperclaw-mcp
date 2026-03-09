"""公共去重模块 - 通用的去重和合并逻辑"""

from __future__ import annotations

from typing import Callable, Iterable, Protocol, TypeVar

from .utils import normalize_whitespace

T = TypeVar("T")


class UniqueKeyable(Protocol):
    """支持唯一键的对象协议"""

    title: str
    abstract: str
    url: str


class PaperKeyable(UniqueKeyable, Protocol):
    """论文对象协议"""

    doi: str
    authors: str
    oa_paper_url: str = ""


class PatentKeyable(UniqueKeyable, Protocol):
    """专利对象协议"""

    patent_number: str
    application_number: str
    assignee: str = ""
    inventors: str = ""


def merge_unique(
    primary: UniqueKeyable,
    incoming: UniqueKeyable,
    *,
    extra_fields: list[str] | None = None,
) -> None:
    """
    通用的字段合并函数

    将 incoming 的非空字段合并到 primary
    extra_fields: 额外需要合并的字段名列表
    """
    # 基础字段
    if incoming.abstract and not primary.abstract:
        primary.abstract = incoming.abstract
    if not primary.url and incoming.url:
        primary.url = incoming.url

    # 额外字段
    if extra_fields:
        for field in extra_fields:
            primary_val = getattr(primary, field, "")
            incoming_val = getattr(incoming, field, "")
            if incoming_val and not primary_val:
                setattr(primary, field, incoming_val)


def dedupe_by_unique_key(
    items: Iterable[T],
    *,
    primary_key_func: Callable[[T], str],
    secondary_key_func: Callable[[T], str],
    merge_func: Callable[[T, T], None] | None = None,
) -> list[T]:
    """
    通用的去重函数

    Args:
        items: 待去重的项目列表
        primary_key_func: 主键提取函数（如 DOI、申请号）
        secondary_key_func: 次键提取函数（如标题指纹）
        merge_func: 合并函数，用于合并重复项

    Returns:
        去重后的项目列表
    """
    by_primary: dict[str, T] = {}
    by_secondary: dict[str, T] = {}
    ordered: list[T] = []

    for item in items:
        # 规范化字段
        if hasattr(item, "title"):
            item.title = normalize_whitespace(item.title)
        if hasattr(item, "abstract"):
            item.abstract = normalize_whitespace(item.abstract)
        if hasattr(item, "url"):
            item.url = normalize_whitespace(item.url)

        primary_key = primary_key_func(item)
        secondary_key = secondary_key_func(item)

        # 优先按主键去重
        if primary_key and primary_key in by_primary:
            existing = by_primary[primary_key]
            if merge_func:
                merge_func(existing, item)
            continue

        # 回退到次键去重
        if secondary_key in by_secondary:
            existing = by_secondary[secondary_key]
            # 如果现有记录没有主键，用新记录替换
            existing_primary = primary_key_func(existing)
            if not existing_primary and primary_key:
                by_secondary[secondary_key] = item
                ordered[ordered.index(existing)] = item
            else:
                if merge_func:
                    merge_func(existing, item)
            continue

        # 新项目
        ordered.append(item)
        if primary_key:
            by_primary[primary_key] = item
        by_secondary[secondary_key] = item

    return ordered


__all__ = [
    "merge_unique",
    "dedupe_by_unique_key",
]
