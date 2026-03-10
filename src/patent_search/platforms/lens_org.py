"""LENS.org 专利搜索器"""

from __future__ import annotations

import httpx

from ..config import Settings
from ..http_client import HTTPClient
from ..models import Patent
from ..utils import normalize_whitespace


async def search_lens_patents(
    client: HTTPClient, *, query: str, limit: int, settings: Settings | None = None
) -> list[Patent]:
    """
    搜索 LENS.org 专利

    使用 LENS Patent API 进行专利搜索。

    注意：client 参数暂时未使用，保留用于未来扩展
    """
    from src.config import Config

    # 获取 API Token
    api_token = Config.LENS_API_KEY
    if not api_token:
        raise Exception("LENS_API_KEY 未配置")

    # LENS API 端点
    api_url = "https://api.lens.org/patent/search"

    # 构建请求体
    request_body = {
        "query": {
            "bool": {
                "must": [
                    {"match": {"abstract": query}},
                    {"match": {"biblio.invention_title.text": query}},
                ]
            }
        },
        "size": limit,
        "include": [
            "biblio",
            "legal_status",
            "abstract",
            "classifications_ipcr",
            "classifications_cpc",
        ],
    }

    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient() as http_client:
        response = await http_client.post(
            api_url, json=request_body, headers=headers, timeout=30.0
        )

        if response.status_code == 200:
            result = response.json()
            raw_data = result.get("data", [])
            patents: list[Patent] = []
            for item in raw_data[:limit]:
                patent = _parse_patent(item)
                if patent:
                    patents.append(patent)
            return patents
        elif response.status_code == 401:
            raise Exception("LENS API 认证失败：请检查 API Token")
        elif response.status_code == 429:
            raise Exception("LENS API 配额已用尽")
        else:
            raise Exception(f"LENS API 错误: {response.status_code}")


def _parse_patent(item: dict) -> Patent | None:
    """将 LENS 专利格式转换为 Patent 模型"""
    if not item:
        return None

    biblio = item.get("biblio") or {}
    legal_status = item.get("legal_status") or {}

    # 标题
    title_obj = biblio.get("invention_title") or {}
    title = normalize_whitespace(title_obj.get("text", ""))

    # 摘要
    abstract_obj = item.get("abstract") or {}
    abstract = normalize_whitespace(abstract_obj.get("text", ""))

    # 专利号
    pub_ref = biblio.get("publication_reference") or {}
    jurisdiction = pub_ref.get("jurisdiction", "")
    doc_number = pub_ref.get("doc_number", "")
    kind = pub_ref.get("kind", "")
    patent_number = (
        f"{jurisdiction}{doc_number}{kind}" if jurisdiction and doc_number else ""
    )

    # 申请号
    app_ref = biblio.get("application_reference") or {}
    app_jurisdiction = app_ref.get("jurisdiction", "")
    app_doc_number = app_ref.get("doc_number", "")
    app_kind = app_ref.get("kind", "")
    application_number = (
        f"{app_jurisdiction}{app_doc_number}{app_kind}"
        if app_jurisdiction and app_doc_number
        else ""
    )

    # 申请人
    parties = biblio.get("parties") or {}
    owners = parties.get("owners_all") or {}
    assignee_list = []
    if isinstance(owners, dict):
        for key, value in owners.items():
            if isinstance(value, dict):
                name = value.get("extracted_name.value")
                if name:
                    assignee_list.append(name)
    assignee = "; ".join(assignee_list) if assignee_list else ""

    # 发明人
    inventors_obj = parties.get("inventors") or {}
    inventor_list = []
    if isinstance(inventors_obj, dict):
        for key, value in inventors_obj.items():
            if isinstance(value, dict):
                name = value.get("extracted_name.value")
                if name:
                    inventor_list.append(name)
    inventors = "; ".join(inventor_list) if inventor_list else ""

    # 日期
    publication_date = item.get("date_published", "")

    app_ref = biblio.get("application_reference") or {}
    filing_date = app_ref.get("date", "")

    # 优先权日
    priority_claims = biblio.get("priority_claims") or {}
    claims = priority_claims.get("claims") or []
    priority_date = ""
    if claims and isinstance(claims, list) and len(claims) > 0:
        priority_date = claims[0].get("date", "")

    # 分类号
    ipc_classifications = biblio.get("classifications_ipcr") or {}
    ipc_class_list = ipc_classifications.get("classifications") or []
    ipc_codes = ""
    if ipc_class_list and isinstance(ipc_class_list, list):
        ipc_codes = "; ".join(
            [c.get("symbol", "") for c in ipc_class_list if c.get("symbol")]
        )

    cpc_classifications = biblio.get("classifications_cpc") or {}
    cpc_class_list = cpc_classifications.get("classifications") or []
    cpc_codes = ""
    if cpc_class_list and isinstance(cpc_class_list, list):
        cpc_codes = "; ".join(
            [c.get("symbol", "") for c in cpc_class_list if c.get("symbol")]
        )

    # 法律状态
    status = legal_status.get("patent_status", "")

    # URL
    lens_id = item.get("lens_id", "")
    url = f"https://www.lens.org/lens/patent/{lens_id}" if lens_id else ""

    return Patent(
        title=title,
        abstract=abstract,
        patent_number=patent_number,
        application_number=application_number,
        assignee=assignee,
        inventors=inventors,
        filing_date=filing_date,
        publication_date=publication_date,
        priority_date=priority_date,
        ipc_codes=ipc_codes,
        cpc_codes=cpc_codes,
        status=status,
        url=url,
        source_platform="LENS",
        extra={"lens_id": lens_id},
    )
