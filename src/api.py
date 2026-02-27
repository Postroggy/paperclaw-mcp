import json

from fastapi import APIRouter, HTTPException

from src.paper_search import search_papers as paper_search_search_papers
from src.paper_search.config import Settings, load_env_file
from src.patent_search import search_patents

from src.config import Config
from src.logger import logger
from src.model import (
    FireCrawlRequest,
    PaperSearchRequest,
    PatentSearchRequest,
    PatentSearchResponse,
    SerpAPISearchRequest,
)
from src.util import firecrawl_scrape_util, realtime_search, stable_search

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


@router.post(
    "/serpapi",
    operation_id="web_search",
    summary="使用 SerpAPI 执行网络搜索",
    description="""
    使用 SerpAPI 执行网络搜索
    Args:
        {
            "q": "Coffee",
            "engine": "google_light",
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
    try:
        if request.engine in Config.STABLE_ENGINE:
            return await stable_search(query=request.q, engine=request.engine)
        else:
            return await realtime_search(query=request.q, engine=request.engine)
    except Exception as e:
        logger.error(f"SerpAPI 搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"SerpAPI 搜索失败: {e}")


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
    try:
        return await firecrawl_scrape_util(url=request.url, parse_pdf=request.parse_pdf)
    except Exception as e:
        logger.error(f"Crawl 抓取失败: {e}")
        raise HTTPException(status_code=500, detail=f"Firecrawl 抓取失败: {e}")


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
    try:
        load_env_file(".env")
        settings = Settings.from_env()

        q_norm = (request.q or "").strip()
        if settings.query_max_chars > 0 and len(q_norm) > int(settings.query_max_chars):
            raise HTTPException(
                status_code=400,
                detail=f"q too long: {len(q_norm)} > max {int(settings.query_max_chars)} chars",
            )

        platforms = [p.strip() for p in (request.platforms or []) if (p or "").strip()]
        if not platforms:
            platforms = DEFAULT_PAPER_SEARCH_PLATFORMS[: int(settings.platforms_max)] if settings.platforms_max > 0 else DEFAULT_PAPER_SEARCH_PLATFORMS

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
            raise HTTPException(
                status_code=400,
                detail=f"too many platforms: {len(platforms)} > max {int(settings.platforms_max)}",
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
    except ValueError as e:
        logger.error(f"PaperSearch 参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"PaperSearch 搜索失败: {e}")
        raise HTTPException(status_code=500, detail=f"PaperSearch 搜索失败: {e}")


@router.post(
    "/patent_search",
    operation_id="patent_search",
    summary="专利搜索（多平台）",
    description="""
    专利搜索（多平台聚合）

    Args:
        {
            "query": "Angiopep-2 LRP1",
            "platforms": ["google_patents"],
            "limit": 10,
            "enable_rerank": true,
            "enable_summary": true
        }

    Returns:
        [
            {
                "title": "专利标题",
                "abstract": "摘要",
                "patent_number": "US1234567B2",
                "application_number": "申请号",
                "assignee": "申请人",
                "inventors": "发明人",
                "filing_date": "申请日",
                "publication_date": "公开日",
                "url": "专利详情页链接",
                "source_platform": "GooglePatents",
                "agent_remark": "中文分析摘要（若配置了LLM）"
            }
        ]
    """,
)
async def patent_search(request: PatentSearchRequest) -> PatentSearchResponse:
    """专利搜索 API"""
    try:
        if not Config.PATENTSEARCH_ENABLED:
            raise HTTPException(status_code=503, detail="专利搜索功能未启用")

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

        return PatentSearchResponse(success=True, data=results)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("专利搜索失败")
        return PatentSearchResponse(success=False, data=[], error=str(e))
