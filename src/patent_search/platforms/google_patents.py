"""Google Patents 搜索器（复用现有 web_search 框架）"""
from __future__ import annotations

from ..config import Settings
from ..http_client import HTTPClient
from ..models import Patent
from ..utils import normalize_whitespace, extract_patent_number


async def search_google_patents(
    client: HTTPClient, *, query: str, limit: int, settings: Settings | None = None
) -> list[Patent]:
    """
    搜索 Google Patents

    复用 src.util.stable_search，支持缓存和 API 密钥轮换。

    注意：client 参数暂时未使用，保留用于未来扩展
    """
    # 延迟导入避免循环依赖
    from src.util import stable_search

    # 调用现有的 stable_search
    raw_results = await stable_search(query, engine="google_patents")

    patents: list[Patent] = []
    for item in raw_results[:limit]:
        patent = _parse_patent(item)
        if patent:
            patents.append(patent)

    return patents


def _parse_patent(item: dict) -> Patent | None:
    """将 SerpAPI/Serper 格式转换为 Patent 模型"""
    if not item:
        return None

    title = normalize_whitespace(item.get("title", ""))
    snippet = normalize_whitespace(item.get("snippet", ""))
    link = item.get("link", "")

    # 尝试从 link 或其他字段提取专利号
    patent_number = extract_patent_number(link)
    if not patent_number:
        # 有些返回格式可能有 patent_number 字段
        patent_number = item.get("patent_number", "")

    # 提取申请人/发明人（如果在 snippet 中）
    assignee = ""
    inventors = ""

    return Patent(
        title=title,
        abstract=snippet,
        patent_number=patent_number,
        url=link,
        source_platform="GooglePatents",
        assignee=assignee,
        inventors=inventors,
    )
