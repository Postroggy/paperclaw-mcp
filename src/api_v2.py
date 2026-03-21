from fastapi import APIRouter

from src.logger import logger
from src.model import WebSearchRequest, WebSearchResponse
from src.util import web_search_util

router = APIRouter(prefix="/api/v2")


@router.post(
    "/web_search",
    operation_id="web_search_v2",
    summary="使用 FireCrawl 执行网络搜索（v2）",
    description="""
    使用 FireCrawl 搜索 API 执行网络搜索

    返回格式：
    {
        "code": 0,
        "msg": "ok",
        "data": [...]
    }

    Args:
        {
            "query": "搜索关键词",
            "sources": ["web", "news"],
            "limit": 10,
            "only_main_content": true
        }
    """,
)
async def web_search(request: WebSearchRequest):
    logger.info(f"向 WebSearch 发送请求: {request.model_dump()}")
    sources_str = ",".join(request.sources or ["web", "news"])

    response = await web_search_util(
        query=request.query,
        sources=sources_str,
        limit=request.limit,
        only_main_content=request.only_main_content,
    )
    return response.model_dump()
