import json

from fastapi import APIRouter

from src.common import load_env_file
from src.config import Config
from src.exceptions import (
    FeatureDisabledError,
    PaperSearchError,
    PatentSearchError,
    SerpAPIError,
    ValidationError,
)
from src.logger import logger
from src.model import (
    FireCrawlRequest,
    PaperSearchRequest,
    PatentSearchRequest,
    SerpAPISearchRequest,
    WebSearchRequest,
    WebSearchResponse,
)
from src.paper_search import search_papers as paper_search_search_papers
from src.paper_search.config import Settings
from src.patent_search import search_patents
from src.util import firecrawl_scrape_util, realtime_search, stable_search, web_search_util

router = APIRouter(prefix="/api")

DEFAULT_PAPER_SEARCH_PLATFORMS = [
    "OpenAlex",
    "SemanticScholar",
    "GoogleScholar",
    "arXiv",
    "PubMed",
    "Crossref",
    "InfoXMed",
]

DEFAULT_PATENT_SEARCH_PLATFORMS = [
    "google_patents",
    "lens",
]


@router.post(
    "/serpapi",
    operation_id="serpapi",
    summary="使用 SerpAPI 执行网络搜索",
    description="""
    使用 SerpAPI 执行网络搜索

    分页说明：
    - Serper 服务：使用 page 参数，每页固定10条；当 limit > 10 时会自动翻页
    - SerpAPI Google/Google_Light：使用 start 参数（从0开始），每页10条
    - SerpAPI Patents：使用 page 和 num 参数

    Args:
        {
            "q": "Coffee",
            "engine": "google_light",
            "page": 1,
            "limit": 20
        }

    Returns:
        [
            {
                'position': 1,
                'title': '标题',
                'link': '链接',
                'date': 'Jan 15, 2024',
                'snippet': '摘要'
            }
        ]
    """,
)
async def serpapi_search(request: SerpAPISearchRequest):
    logger.info(f"向 Search 发送请求: {request.model_dump()}")
    if request.engine in Config.STABLE_ENGINE:
        return await stable_search(
            query=request.q,
            engine=request.engine,
            page=request.page,
            limit=request.limit,
        )
    return await realtime_search(
        query=request.q, engine=request.engine, page=request.page, limit=request.limit
    )


@router.post(
    "/firecrawl",
    operation_id="web_crawl",
    summary="使用 FireCrawl 抓取网站内容",
    description="""
    使用 FireCrawl 抓取网站内容，优先使用本地服务，失败时回退到云服务
    返回说明：
    - type: markdown | pdf
    - content:
        - PDF: 返回 PDF 内容，使用 base64 编码
        - Markdown: 返回 Markdown 内容，使用 base64 编码
    Args:
        {
            "url": "",
            "parse_pdf": False # 是否解析pdf，如果False，返回Base64编码的pdf内容
        }
    Returns:
        {
            "type": "pdf",
            "content": "..."
        }
    """,
)
async def firecrawl_crawl(request: FireCrawlRequest):
    logger.info(f"向 Crawl 发送请求: {request.model_dump()}")
    return await firecrawl_scrape_util(url=request.url, parse_pdf=request.parse_pdf)


@router.post(
    "/web_search",
    operation_id="web_search",
    summary="使用 FireCrawl 执行网络搜索",
    description="""
    使用 FireCrawl 搜索 API 执行网络搜索

    Args:
        {
            "query": "搜索关键词",
            "sources": ["web", "news"],  // 可选
            "limit": 10,  // 可选，默认10
            "only_main_content": true  // 可选，默认true
        }

    Returns:
        [
            {
                "url": "链接",
                "title": "标题",
                "markdown": "内容markdown",
                "summary": "摘要",
            }
        ]
    """,
)
async def web_search(request: WebSearchRequest):
    logger.info(f"向 WebSearch 发送请求: {request.model_dump()}")
    # 将列表转换为逗号分隔字符串（用于缓存）
    sources_str = ",".join(request.sources or ["web", "news"])

    response = await web_search_util(
        query=request.query,
        sources=sources_str,
        limit=request.limit,
        only_main_content=request.only_main_content,
    )
    return response.model_dump()


@router.post(
    "/paper_search",
    operation_id="paper_search",
    summary="学术搜索（多平台）",
    description="""
    学术搜索（多平台聚合）

    Args:
        {
            "q": "large language model retrieval",
            "platforms": ["OpenAlex", "SemanticScholar", "GoogleScholar", "arXiv", "PubMed", "Crossref", "InfoXMed"],
            "final_limit": 10,
            "summary_enabled": false
        }

    Returns:
        [
            {
                "title": "标题",
                "abstract": "摘要",
                "url": "落地页链接",
                "doi": "10.xxxx/xxxx",
                "authors": "A; B; C",
                "pdf_url": "",
                "oa_paper_url": "可直接下载的OA PDF链接（若可获取）",
                "agent_remark": "中文摘要/相关性说明（若配置了LLM）",
                "source_platform": "OpenAlex | SemanticScholar | GoogleScholar | arXiv | PubMed | Crossref | InfoXMed"
            }
        ]
    """,
)
async def paper_search(request: PaperSearchRequest):
    load_env_file(".env")
    settings = Settings.from_env()

    q_norm = (request.q or "").strip()
    if settings.query_max_chars > 0 and len(q_norm) > int(settings.query_max_chars):
        raise ValidationError(
            detail=f"q too long: {len(q_norm)} > max {int(settings.query_max_chars)} chars"
        )

    platforms = [p.strip() for p in (request.platforms or []) if (p or "").strip()]
    if not platforms:
        platforms = (
            DEFAULT_PAPER_SEARCH_PLATFORMS[: int(settings.platforms_max)]
            if settings.platforms_max > 0
            else DEFAULT_PAPER_SEARCH_PLATFORMS
        )

    # Dedupe platforms (preserve order), so the max limit is applied to unique platforms.
    seen: set[str] = set()
    platforms_deduped: list[str] = []
    for p in platforms:
        key = "".join(ch for ch in (p or "").casefold() if ch.isalnum())
        if not key or key in seen:
            continue
        platforms_deduped.append(p)
        seen.add(key)
    platforms = platforms_deduped

    if settings.platforms_max > 0 and len(platforms) > int(settings.platforms_max):
        raise ValidationError(
            detail=f"too many platforms: {len(platforms)} > max {int(settings.platforms_max)}"
        )

    logger.info(
        "向 PaperSearch 发送请求: q_len={} platforms_n={} final_limit={} summary_enabled={}",
        len(q_norm),
        len(platforms),
        request.final_limit,
        request.summary_enabled,
    )
    result_json = await paper_search_search_papers(
        query=request.q,
        platforms=platforms,
        final_limit=request.final_limit,
        summary_enabled=request.summary_enabled,
    )
    return json.loads(result_json)


@router.post(
    "/patent_search",
    operation_id="patent_search",
    summary="专利搜索（多平台）",
    description="""
    专利搜索（多平台聚合）

    Args:
        {
            "query": "Angiopep-2 LRP1",
            "platforms": ["google_patents", "lens"],
            "limit": 10,
            "enable_rerank": false,
            "enable_summary": false
        }

    Returns:
        [
            {
                "title": "专利标题",
                "abstract": "摘要",
                "url": "落地页链接",
                "patent_number": "专利号",
                "assignee": "专利权人",
                "filing_date": "申请日期",
                "publication_date": "公开日期",
                "agent_remark": "中文摘要/相关性说明（若启用 LLM）",
                "source_platform": "google_patents | lens"
            }
        ]
    """,
)
async def patent_search(request: PatentSearchRequest):
    """专利搜索 API"""
    if not Config.PATENTSEARCH_ENABLED:
        raise FeatureDisabledError(feature="专利搜索功能")

    logger.info(
        "向 PatentSearch 发送请求: query_len={} platforms={} limit={} rerank={} summary={}",
        len(request.query),
        request.platforms,
        request.limit,
        request.enable_rerank,
        request.enable_summary,
    )

    results = await search_patents(
        query=request.query,
        platforms=request.platforms,
        limit=request.limit,
        enable_rerank=request.enable_rerank,
        enable_summary=request.enable_summary,
    )
    return results
