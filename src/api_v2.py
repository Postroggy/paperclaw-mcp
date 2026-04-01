from fastapi import APIRouter

from src.config import Config
from src.error_codes import ERROR_MESSAGES, ErrorCode
from src.error_codes import (
    FeatureDisabledResponse,
    SuccessResponse,
    V2Response,
)
from src.exceptions import V2APIError
from src.logger import logger
from src.model import PatentSearchRequest, WebFetchRequest, WebSearchRequest
from src.patent_search import search_patents
from src.util import web_fetch_util, web_search_util

router = APIRouter(prefix="/api/v2")


@router.post(
    "/web_search",
    operation_id="web_search_v2",
    summary="使用 FireCrawl 执行网络搜索（v2）",
    description="""
    使用 FireCrawl 搜索 API 执行网络搜索

    **请求参数**：
    ```json
    {
        "query": "搜索关键词",
        "sources": ["web", "news"],    // 可选，数据源列表，可选值: web, news
        "limit": 10,                    // 可选，返回结果数量上限，默认 10
        "only_main_content": true       // 可选，是否仅提取主要内容，默认 true
    }
    ```

    **响应格式**（v2 标准格式）：
    ```json
    {
        "code": 0,                      // 状态码: 0=成功, -1=失败
        "msg": "ok",                    // 响应消息
        "data": [                       // 搜索结果列表
            {
                "url": "https://example.com",
                "title": "标题",
                "markdown": "Markdown 格式内容",
                "summary": "摘要"
            }
        ]
    }
    ```

    **注意**：v2 版本返回标准响应格式 `{code, msg, data}`，与直接返回数据的 v1 接口（如 `/api/serpapi`）不同。
    """,
    response_model=V2Response,
    responses={
        200: {
            "description": "搜索成功",
            "content": {
                "application/json": {
                    "example": {
                        "code": 0,
                        "msg": "ok",
                        "data": [
                            {
                                "url": "https://example.com",
                                "title": "示例标题",
                                "markdown": "内容摘要...",
                                "summary": "简短摘要",
                            }
                        ],
                    }
                }
            },
        }
    },
)
async def web_search(request: WebSearchRequest) -> V2Response:
    """执行网络搜索并返回标准格式响应"""
    logger.info(f"向 WebSearch 发送请求: {request.model_dump()}")
    sources_str = ",".join(request.sources or ["web", "news"])

    response = await web_search_util(
        query=request.query,
        sources=sources_str,
        limit=request.limit,
        only_main_content=request.only_main_content,
    )
    return response


@router.post(
    "/web_fetch",
    operation_id="web_fetch_v2",
    summary="使用 FireCrawl 爬取指定 URL 内容（v2）",
    description="""
    使用 FireCrawl v2 Scrape API 爬取指定 URL 的网页内容

    **请求参数**：
    ```json
    {
        "url": "https://example.com",              // 必填，目标 URL
        "only_main_content": true,                  // 可选，是否仅提取主要内容，默认 true
        "formats": ["markdown", "summary"]          // 可选，输出格式列表，可选值: markdown, summary, html
    }
    ```

    **响应格式**（v2 标准格式）：
    ```json
    {
        "code": 0,                                  // 状态码: 0=成功, -1=失败
        "msg": "ok",                                // 响应消息
        "data": [                                   // 爬取结果列表（通常只有一项）
            {
                "url": "https://example.com",
                "title": "页面标题",
                "description": "页面描述",
                "markdown": "Markdown 格式内容",
                "summary": "页面摘要",
                "language": "zh"
            }
        ]
    }
    ```

    **注意**：v2 版本返回标准响应格式 `{code, msg, data}`，与直接返回数据的 v1 接口（如 `/api/firecrawl`）不同。
    """,
    response_model=V2Response,
    responses={
        200: {
            "description": "爬取成功",
            "content": {
                "application/json": {
                    "example": {
                        "code": 0,
                        "msg": "ok",
                        "data": [
                            {
                                "url": "https://example.com",
                                "title": "示例页面标题",
                                "description": "页面描述信息",
                                "markdown": "# 标题\n\n正文内容...",
                                "summary": "页面内容摘要",
                                "language": "zh",
                            }
                        ],
                    }
                }
            },
        }
    },
)
async def web_fetch(request: WebFetchRequest) -> V2Response:
    """爬取指定 URL 内容并返回标准格式响应"""
    logger.info(f"向 WebFetch 发送请求: url={request.url}")

    formats_str = ",".join(request.formats or ["markdown", "summary"])

    response = await web_fetch_util(
        url=request.url,
        only_main_content=request.only_main_content,
        formats=formats_str,
    )
    return response


@router.post(
    "/patent_search",
    operation_id="patent_search_v2",
    summary="专利搜索（多平台）v2",
    description="""
    专利搜索（多平台聚合）

    **请求参数**：
    ```json
    {
        "query": "Angiopep-2 LRP1",          // 搜索关键词
        "platforms": ["google_patents", "lens"],  // 可选，搜索平台列表
        "limit": 10,                         // 可选，返回结果数量，默认 10
        "enable_rerank": false,              // 可选，启用 LLM 重排序，默认 false
        "enable_summary": false              // 可选，启用中文摘要生成，默认 false
    }
    ```

    **响应格式**（v2 标准格式）：
    ```json
    {
        "code": 0,                           // 状态码: 0=成功, -1=失败
        "msg": "ok",                         // 响应消息
        "data": [                            // 专利搜索结果列表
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
    }
    ```

    **注意**：v2 版本返回标准响应格式 `{code, msg, data}`，与直接返回数据的 v1 接口（如 `/api/serpapi`）不同。
    """,
    response_model=V2Response,
    responses={
        200: {
            "description": "搜索成功",
            "content": {
                "application/json": {
                    "example": {
                        "code": 0,
                        "msg": "ok",
                        "data": [
                            {
                                "title": "示例专利标题",
                                "abstract": "专利摘要...",
                                "url": "https://patents.example.com/123",
                                "patent_number": "US12345678",
                                "assignee": "专利权人名称",
                                "filing_date": "2020-01-01",
                                "publication_date": "2021-01-01",
                                "agent_remark": "中文摘要说明",
                                "source_platform": "google_patents",
                            }
                        ],
                    }
                }
            },
        }
    },
)
async def patent_search(request: PatentSearchRequest) -> V2Response:
    """执行专利搜索并返回标准格式响应"""
    if not Config.PATENTSEARCH_ENABLED:
        raise V2APIError(
            code=ErrorCode.FEATURE_DISABLED,
            msg=ERROR_MESSAGES[ErrorCode.FEATURE_DISABLED],
        )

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
    return SuccessResponse(data=results)
