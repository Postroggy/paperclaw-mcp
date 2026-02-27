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

    # 调用现有的 stable_search，直接获取原始 Serper 数据
    from src.config import Config
    import httpx

    global SERPER_API_KEYS
    SERPER_API_KEYS = Config.SERPER_API_KEY.split(",")

    while SERPER_API_KEYS:
        api_key = SERPER_API_KEYS[0]
        async with httpx.AsyncClient() as http_client:
            params = {"q": query, "apiKey": api_key}
            response = await http_client.get(
                Config.SERPER_SERVER + "/patents", params=params
            )

            if response.status_code == 200:
                result = response.json()
                raw_results = result.get("organic", [])
                patents: list[Patent] = []
                for item in raw_results[:limit]:
                    patent = _parse_patent(item)
                    if patent:
                        patents.append(patent)
                return patents
            else:
                if response.status_code == 429:
                    SERPER_API_KEYS = SERPER_API_KEYS[1:]
                    continue
                raise Exception(f"Serper error: {response.status_code}")

    raise Exception("Serper KEYS EMPTY")


def _parse_patent(item: dict) -> Patent | None:
    """将 Serper 专利格式转换为 Patent 模型"""
    if not item:
        return None

    title = normalize_whitespace(item.get("title", ""))
    snippet = normalize_whitespace(item.get("snippet", ""))
    link = item.get("link", "")

    # 专利号 - Serper 使用 publicationNumber
    patent_number = item.get("publicationNumber", "")

    # 申请号
    application_number = item.get("applicationNumber", "")

    # 申请人
    assignee = item.get("assignee", "")

    # 发明人
    inventor = item.get("inventor", "")
    inventors = inventor if inventor else ""

    # 日期
    filing_date = item.get("filingDate", "")
    publication_date = item.get("publicationDate", "")
    priority_date = item.get("priorityDate", "")

    # PDF 链接
    pdf_url = item.get("pdfUrl", "")

    return Patent(
        title=title,
        abstract=snippet,
        patent_number=patent_number,
        application_number=application_number,
        assignee=assignee,
        inventors=inventors,
        filing_date=filing_date,
        publication_date=publication_date,
        priority_date=priority_date,
        url=link,
        pdf_url=pdf_url,
        source_platform="GooglePatents",
    )
