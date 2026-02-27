"""专利搜索核心逻辑"""
from __future__ import annotations

from typing import Iterable

from .models import Patent
from .utils import normalize_whitespace, title_fingerprint


def _merge_into(primary: Patent, incoming: Patent) -> None:
    """将 incoming 的非空字段合并到 primary"""
    if incoming.abstract and not primary.abstract:
        primary.abstract = incoming.abstract
    if not primary.url and incoming.url:
        primary.url = incoming.url
    if not primary.patent_number and incoming.patent_number:
        primary.patent_number = incoming.patent_number
    if not primary.application_number and incoming.application_number:
        primary.application_number = incoming.application_number
    if not primary.assignee and incoming.assignee:
        primary.assignee = incoming.assignee
    if not primary.inventors and incoming.inventors:
        primary.inventors = incoming.inventors


def _dedupe_patents(patents: Iterable[Patent]) -> list[Patent]:
    """
    专利去重

    优先级：
    1. application_number（申请号）作为主键
    2. title_fingerprint（标题指纹）作为回退
    """
    by_app_number: dict[str, Patent] = {}
    by_title: dict[str, Patent] = {}
    ordered: list[Patent] = []

    for patent in patents:
        # 规范化字段
        patent.title = normalize_whitespace(patent.title)
        patent.abstract = normalize_whitespace(patent.abstract)
        patent.patent_number = normalize_whitespace(patent.patent_number)
        patent.application_number = normalize_whitespace(patent.application_number)

        app_number_key = patent.application_number
        title_key = title_fingerprint(patent.title)

        # 优先按申请号去重
        if app_number_key and app_number_key in by_app_number:
            _merge_into(by_app_number[app_number_key], patent)
            continue

        # 回退到标题去重
        if title_key in by_title:
            existing = by_title[title_key]
            # 如果现有记录没有申请号，用新记录替换
            if not existing.application_number and app_number_key:
                by_title[title_key] = patent
                ordered[ordered.index(existing)] = patent
            else:
                _merge_into(existing, patent)
            continue

        # 新专利
        ordered.append(patent)
        if app_number_key:
            by_app_number[app_number_key] = patent
        by_title[title_key] = patent

    return ordered
