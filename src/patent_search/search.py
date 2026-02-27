"""专利搜索核心逻辑"""
from __future__ import annotations

import asyncio
from typing import Iterable

from .config import Settings
from .http_client import HTTPClient
from .llm import LLMConfig, generate_agent_remarks_batch, rerank
from .models import Patent
from .platforms import resolve_platform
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


async def _search_all_platforms(
    client: HTTPClient,
    query: str,
    platform_names: list[str],
    settings: Settings,
) -> list[Patent]:
    """并发搜索所有平台"""
    async def search_one(platform_name: str) -> list[Patent]:
        searcher = resolve_platform(platform_name)
        if not searcher:
            return []
        limit = settings.limit_for_platform(platform_name)
        return await searcher(client, query=query, limit=limit, settings=settings)

    tasks = [search_one(name) for name in platform_names]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    all_patents: list[Patent] = []
    for result in results:
        if isinstance(result, Exception):
            continue
        if isinstance(result, list):
            all_patents.extend(result)

    return all_patents


async def _rerank_patents(
    client: HTTPClient,
    query: str,
    patents: list[Patent],
    settings: Settings,
) -> list[Patent]:
    """使用 LLM 对专利进行重排序"""
    if not settings.rerank_model:
        return patents

    # 构建文档列表
    docs = []
    for p in patents:
        text = f"{p.title}\n{p.abstract}"
        if len(text) > settings.rerank_max_doc_chars:
            text = text[:settings.rerank_max_doc_chars]
        docs.append(text)

    try:
        llm_config = LLMConfig(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.rerank_model,
        )
        scores = await rerank(llm_config, query=query, docs=docs, timeout_s=settings.rerank_timeout_s)

        # 按分数排序
        scored = list(zip(patents, scores))
        scored.sort(key=lambda x: x[1], reverse=True)
        return [p for p, _ in scored]
    except Exception:
        # 重排序失败，返回原顺序
        return patents


async def _generate_summaries(
    client: HTTPClient,
    patents: list[Patent],
    settings: Settings,
) -> list[Patent]:
    """批量生成中文摘要或获取 PDF 内容"""
    if not patents:
        return patents

    limit = min(len(patents), settings.summary_max_patents)
    patents_to_summarize = patents[:limit]

    # 复用 PDF 下载函数
    from src.util import download_pdf

    for patent in patents_to_summarize:
        # 优先使用 PDF 内容
        if patent.pdf_url:
            try:
                pdf_content = await download_pdf(patent.pdf_url)
                if pdf_content:
                    # 将 PDF base64 存入 agent_remark
                    patent.agent_remark = pdf_content
                    continue
            except Exception:
                pass

        # PDF 失败或没有 PDF，使用 LLM 生成摘要
        if settings.summary_enabled and settings.summary_model:
            text = f"标题：{patent.title}\n摘要：{patent.abstract}"
            if len(text) > settings.summary_abstract_max_chars:
                text = text[:settings.summary_abstract_max_chars]

            prompt = (
                "请用中文总结该专利的核心技术创新点、保护范围和可能的竞争对手。"
                "输出格式简洁明了，不超过 200 字。"
            )

            try:
                llm_config = LLMConfig(
                    base_url=settings.llm_base_url,
                    api_key=settings.llm_api_key,
                    model=settings.summary_model or settings.rerank_model,
                )

                summary = await generate_agent_remarks_batch(
                    llm_config,
                    texts=[text],
                    prompt=prompt,
                    max_concurrency=1,
                )
                if summary:
                    patent.agent_remark = summary[0]
            except Exception:
                pass

    return patents


async def search_patents(
    query: str,
    platforms: list[str] | None = None,
    limit: int = 10,
    enable_rerank: bool = True,
    enable_summary: bool = True,
) -> list[dict]:
    """
    专利搜索主入口

    Args:
        query: 搜索关键词
        platforms: 指定平台列表（默认全部）
        limit: 返回结果数量
        enable_rerank: 启用 LLM 重排序
        enable_summary: 启用中文摘要生成

    Returns:
        专利字典列表
    """
    settings = Settings.from_env()
    client = HTTPClient()

    # 默认平台
    platform_names = platforms or ["google_patents"]

    # 1. 并发搜索
    results = await _search_all_platforms(client, query, platform_names, settings)

    # 2. 去重
    patents = _dedupe_patents(results)

    # 3. LLM 重排序（可选）
    if enable_rerank and settings.rerank_model:
        patents = await _rerank_patents(client, query, patents, settings)

    # 4. 截取最终数量
    patents = patents[:limit]

    # 5. 批量生成中文摘要（可选）
    if enable_summary and settings.summary_enabled:
        patents = await _generate_summaries(client, patents, settings)

    # 6. 转换为字典
    return [p.to_dict() for p in patents]
