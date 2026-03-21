from typing import Dict, List, Any

from fastapi import APIRouter
from pydantic import BaseModel

from src.logger import logger
from src.model import WebSearchRequest, WebSearchResponse
from src.util import web_search_util

router = APIRouter(prefix="/api/v2")


class WebSearchResultItem(BaseModel):
    """WebSearch 搜索结果项"""

    url: str
    title: str
    markdown: str | None = None
    summary: str | None = None


class WebSearchV2Response(BaseModel):
    """WebSearch v2 标准响应格式"""

    code: int = 0
    msg: str = "ok"
    data: List[Dict[str, Any]] = []


@router.post(
    "/web_search",
    operation_id="web_search_v2",
    summary="使用 FireCrawl 执行网络搜索（v2）",
    description="""
    使用 FireCrawl 搜索 API 执行网络搜索

    **注意**：v2 版本返回标准响应格式，与直接返回数据的 v1 接口不同。
    """,
    response_model=WebSearchV2Response,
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
                                "summary": "简短摘要"
                            }
                        ]
                    }
                }
            }
        }
    },
)
async def web_search(request: WebSearchRequest) -> WebSearchResponse:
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
