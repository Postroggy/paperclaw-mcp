from fastapi import APIRouter, HTTPException

from src.logger import logger
from src.model import FireCrawlRequest, SerpAPISearchRequest
from src.util import firecrawl_scrape_util, serpapi_search_util

router = APIRouter(prefix="/api")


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

    logger.info(f"向 SerpAPI 发送请求: {request.model_dump()}")
    try:
        return await serpapi_search_util(query=request.q, engine=request.engine)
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
    logger.info(f"向 Firecrawl 发送请求: {request.model_dump()}")
    try:
        return await firecrawl_scrape_util(url=request.url, parse_pdf=request.parse_pdf)
    except Exception as e:
        logger.error(f"Firecrawl 抓取失败: {e}")
        raise HTTPException(status_code=500, detail=f"Firecrawl 抓取失败: {e}")
