"""LENS.org 专利搜索器"""

from __future__ import annotations

from urllib.parse import quote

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

    使用 LENS Patent API 进行专利搜索（GET 请求）

    API 文档: https://docs.api.lens.org/request-patent.html
    GET 格式: https://api.lens.org/patent/search?token=XXX&query=XXX&size=10
    """

    from src.config import Config

    # 获取 API Token
    api_token = Config.LENS_API_KEY
    if not api_token:
        raise Exception("LENS_API_KEY 未配置")

    # 构建查询参数
    # 使用简单的字符串查询
    params = {
        "token": api_token,
        "query": query,
        "size": str(limit),
        "include": "biblio,legal_status,abstract,description",
        "sort": "desc(year_published)",
    }

    # 构建 URL（使用 GET 请求）
    # 格式: https://api.lens.org/patent/search?token=XXX&query=XXX&size=10&include=XXX&sort=XXX
    query_string = "&".join(f"{k}={quote(str(v), safe='')}" for k, v in params.items())
    url = f"https://api.lens.org/patent/search?{query_string}"

    headers = {"Accept": "application/json"}

    async with httpx.AsyncClient() as http_client:
        response = await http_client.get(url, headers=headers, timeout=30.0)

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
            error_detail = response.text
            raise Exception(f"LENS API 错误: {response.status_code} - {error_detail}")


def _parse_patent(item: dict) -> Patent | None:
    """将 LENS 专利格式转换为 Patent 模型"""
    if not item:
        return None

    biblio = item.get("biblio") or {}
    legal_status = item.get("legal_status") or {}

    # 标题 - invention_title 是列表
    title_list = biblio.get("invention_title") or []
    title = ""
    if isinstance(title_list, list) and title_list:
        title = normalize_whitespace(title_list[0].get("text", ""))

    # 摘要 - abstract 是列表或字典
    abstract_data = item.get("abstract") or {}
    abstract = ""
    if isinstance(abstract_data, list) and abstract_data:
        abstract = normalize_whitespace(abstract_data[0].get("text", ""))
    elif isinstance(abstract_data, dict):
        abstract = normalize_whitespace(abstract_data.get("text", ""))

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

    # 申请人 - 使用 applicants 字段，是列表
    parties = biblio.get("parties") or {}
    applicants = parties.get("applicants") or []
    assignee_list = []
    if isinstance(applicants, list):
        for applicant in applicants:
            name = applicant.get("extracted_name", {}).get("value", "")
            if name:
                assignee_list.append(name)
    assignee = "; ".join(assignee_list) if assignee_list else ""

    # 发明人 - inventors 是列表
    inventors_list = parties.get("inventors") or []
    inventor_names = []
    if isinstance(inventors_list, list):
        for inventor in inventors_list:
            name = inventor.get("extracted_name", {}).get("value", "")
            if name:
                inventor_names.append(name)
    inventors = "; ".join(inventor_names) if inventor_names else ""

    # 日期
    publication_date = item.get("date_published", "")
    filing_date = app_ref.get("date", "")

    # 优先权日
    priority_claims = biblio.get("priority_claims") or {}
    earliest_claim = priority_claims.get("earliest_claim") or {}
    priority_date = earliest_claim.get("date", "")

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

    # 描述/详细说明
    description_obj = item.get("description") or {}
    description_text = ""
    if isinstance(description_obj, dict):
        description_text = normalize_whitespace(description_obj.get("text", ""))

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
        extra={
            "lens_id": lens_id,
            "description": description_text,
        },
    )
