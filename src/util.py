import asyncio
import base64
import re
from urllib.parse import urlparse

import httpx
from async_lru import alru_cache
from firecrawl import AsyncFirecrawl

from src.config import Config
from src.logger import logger
from src.model import FireCrawlSuccessResponse

SERPAPI_API_KEYS = Config.SERPAPI_API_KEY.split(",")
SERPER_API_KEYS = Config.SERPER_API_KEY.split(",")
FIRECRAWL_API_KEYS = Config.FIRECRAWL_API_KEY.split(",")
ENGINE_MAPS = {
    "google": "search",
    "google_light": "search",
    "google_scholar": "scholar",
    "google_patents": "patents",
}


def is_base64(s, url_safe=False):
    # 处理URL安全版Base64（替换 `-`/`_` 为 `+`/`/`）
    if url_safe:
        s = s.replace("-", "+").replace("_", "/")

    if len(s) % 4 != 0:
        return False

    # 检查字符集（仅允许Base64有效字符和末尾补位符）
    if not re.match(r"^[A-Za-z0-9+/]+={0,2}$", s):
        return False

    try:
        base64.b64decode(s, validate=True)
        return True
    except Exception:
        return False


def convert_serper_to_serpapi(serper_data_list):
    """
    将 Serper 格式的学术搜索结果列表转换为 Serpapi 格式。

    Args:
        serper_data_list (list): 包含 Serper 格式字典的列表。

    Returns:
        list: 包含 Serpapi 格式字典的列表。
    """
    serpapi_list = []

    for position, item in enumerate(serper_data_list, start=1):
        # 提取核心信息
        title = item.get("title")
        link = item.get("link")
        snippet = item.get("snippet")
        result_id = item.get("id")
        year = item.get("year")
        cited_by_count = item.get("citedBy")
        publication_info_summary = item.get("publicationInfo", "")
        pdf_link = item.get("pdfUrl")

        # 尝试从 publicationInfo 总结中提取主要作者和出版信息
        # 这只是一个粗略的解析，因为 publicationInfo 是一个字符串
        authors = []
        if publication_info_summary:
            # 假设第一个是主要作者，后面的可能是期刊/年份
            parts = [
                p.strip() for p in publication_info_summary.split(" - ") if p.strip()
            ]
            if parts:
                # 简单地将作者字符串作为唯一作者
                authors = [
                    {"name": author}
                    for author in parts[0].replace("…", "").strip().split(", ")
                ]

        # 构造 publication_info 字段
        publication_info = {
            "summary": publication_info_summary or "N/A",
            "authors": authors,
        }

        # 构造 resources 字段 (仅当有 PDF 链接时)
        resources = []
        if pdf_link:
            # 尝试从 link 或 pdfUrl 提取域名作为 title
            try:
                domain = urlparse(pdf_link).netloc
                domain = ".".join(domain.split(".")[-2:])
                resources.append(
                    {"title": domain, "file_format": "PDF", "link": pdf_link}
                )
            except:
                pass

        # 构造最终的 Serpapi 字典
        serpapi_item = {
            "position": position,
            "title": title,
            "result_id": result_id,
            "link": link,
            "snippet": snippet,
            "publication_info": publication_info,
            "inline_links": {"cited_by": {"total": cited_by_count}},
        }

        # 仅在有内容时添加 resources 字段
        if resources:
            serpapi_item["resources"] = resources

        serpapi_list.append(serpapi_item)

    return serpapi_list


async def is_key_valid(api_key: str) -> bool:
    """
    验证 Firecrawl API Key 是否有效
    """
    try:
        client = AsyncFirecrawl(api_key=api_key)
        # 调用一个轻量级接口验证 key 有效性
        usage = await client.get_credit_usage()
        return True if usage.remaining_credits > 0 else False
    except Exception as e:
        logger.warning(f"API Key 验证失败 [{api_key}]: {str(e)}")
        return False


async def get_valid_api_key(api_keys: list[str]) -> str:
    """
    并发验证多个 API Key，返回第一个有效的 Key
    """
    tasks = [is_key_valid(api_key) for api_key in api_keys]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    valid_keys = [
        api_keys[i]
        for i, result in enumerate(results)
        if isinstance(result, bool) and result
    ]

    if valid_keys:
        return valid_keys[0]
    else:
        return ""


async def download_pdf(url: str) -> str:
    """
    下载 PDF 文件并返回 base64 编码的内容。
    如果 URL 指向的资源不是 PDF，则直接返回空字符串。
    """
    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            },
            timeout=httpx.Timeout(20.0, connect=10.0),
        ) as client:
            try:
                head_resp = await client.head(url)
                head_resp.raise_for_status()
                content_type = head_resp.headers.get("Content-Type", "").lower()

                if content_type:
                    if not content_type.startswith("application/pdf"):
                        logger.info(
                            f"HEAD 检测到非 PDF 类型，跳过下载: {content_type} ({url})"
                        )
                        return ""

            except httpx.RequestError as e:
                logger.warning(f"HEAD 请求失败，继续尝试下载: {url} ({e})")
            except httpx.HTTPStatusError as e:
                logger.warning(
                    f"HEAD 请求返回状态异常 {e.response.status_code}，继续尝试下载: {url}"
                )

            get_resp = await client.get(url)
            get_resp.raise_for_status()

            final_type = get_resp.headers.get("Content-Type", "").lower()
            if not final_type.startswith("application/pdf"):
                return ""

            return base64.b64encode(get_resp.content).decode("utf-8")

    except httpx.TimeoutException:
        logger.error(f"下载超时: {url}")
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP 错误: {url} ({e.response.status_code})")
    except Exception as e:
        logger.exception(f"下载 PDF 时发生未知错误: {url} ({e})")

    return ""


async def http_search(client, method, url, params=None, json=None):
    return await client.getattr(method)(url, params=params, json=json)


@alru_cache(maxsize=Config.STABLE_CACHE_MAXSIZE, ttl=Config.STABLE_CACHE_TTL)
async def stable_search(query: str, engine: str = "google"):
    """稳定的search，例如，文献search"""
    return await search_server(query, engine)


@alru_cache(maxsize=Config.REALTIME_CACHE_MAXSIZE, ttl=Config.REALTIME_CACHE_TTL)
async def realtime_search(query: str, engine: str = "google"):
    """实时的search，例如，新闻等"""
    return await search_server(query, engine)


async def search_server(query: str, engine: str = "google"):
    """搜索服务"""
    if Config.SEARCH_ENABLE == "SERPAPI":
        return await serpapi_search_util(query=query, engine=engine)
    elif Config.SEARCH_ENABLE == "SERPER":
        return await serper_search_util(query=query, engine=engine)
    else:
        logger.error(f"Not Suppor Search: {Config.SEARCH_ENABLE}")
        return {}


async def serpapi_search_util(query: str, engine: str = "google") -> list:
    global SERPAPI_API_KEYS
    while SERPAPI_API_KEYS:
        api_key = SERPAPI_API_KEYS[0]
        async with httpx.AsyncClient() as client:
            params = {"q": query, "engine": engine}
            logger.info(
                f"正在使用 SerpAPI 搜索: {Config.SERPAPI_SERVER + '/search'} {params}"
            )
            params["api_key"] = api_key
            response = await client.get(
                Config.SERPAPI_SERVER + "/search", params=params
            )
            if response.status_code == 200:
                result = response.json()
                return result.get("organic_results", [])
            else:
                if (
                    response.status_code == 429
                    and "Your account has run out of searches" in response.text
                ):
                    SERPAPI_API_KEYS = SERPAPI_API_KEYS[1:]
                    logger.error(
                        f"SerpAPI Key Out of searches :{api_key[:5]}...{api_key[-5:]}"
                    )
                    continue

                logger.error(f"SerpAPI 错误: {response.status_code} - {response.text}")
                raise Exception(
                    f"SerpAPI error: {response.status_code} - {response.text}"
                )

    logger.error("SerpAPI KEYS EMPTY")
    raise Exception("SerpAPI Error")


async def serper_search_util(query: str, engine: str = ""):
    global SERPER_API_KEYS
    while SERPER_API_KEYS:
        api_key = SERPER_API_KEYS[0]
        async with httpx.AsyncClient() as client:
            url_path = ENGINE_MAPS.get(engine)
            if not url_path:
                logger.warning(f"New Engine For Serper: {engine}")
                url_path = engine.split("_")[-1]
            params = {"q": query}
            logger.info(
                f"正在使用 Serper 搜索: {Config.SERPER_SERVER + f'/{url_path}'} {params}"
            )
            params["apiKey"] = api_key
            response = await client.get(
                Config.SERPER_SERVER + f"/{url_path}", params=params
            )

            if response.status_code == 200:
                result = response.json()
                return convert_serper_to_serpapi(result.get("organic", []))
            else:
                if response.status_code == 429:
                    SERPER_API_KEYS = SERPER_API_KEYS[1:]
                    logger.error(
                        f"Serper Key Out of searches :{api_key[:5]}...{api_key[-5:]}"
                    )
                    continue

                logger.error(f"Serper 错误: {response.status_code} - {response.text}")
                raise Exception(
                    f"Serper error: {response.status_code} - {response.text}"
                )

    logger.error("Serper KEYS EMPTY")
    raise Exception("Serper Error")


@alru_cache(maxsize=Config.REALTIME_CACHE_MAXSIZE, ttl=Config.REALTIME_CACHE_TTL)
async def firecrawl_scrape_util(url, parse_pdf=False) -> FireCrawlSuccessResponse:
    # 优先尝试下载pdf
    if not parse_pdf:
        pdf_content = await download_pdf(url)
        if pdf_content:
            return FireCrawlSuccessResponse(type="pdf", content=pdf_content)

    firecrawl_configs = []
    if Config.SELF_FIRECRAWL_SERVER:
        firecrawl_configs.append(
            {
                "api_key": list(filter(None, Config.SELF_FIRECRAWL_API_KEY.split(","))),
                "api_url": Config.SELF_FIRECRAWL_SERVER,
                "timeout": Config.SELF_FIRECRAWL_TIMEOUT,
            }
        )

    if Config.FIRECRAWL_API_KEY and Config.FIRECRAWL_SERVER:
        api_keys = list(filter(None, Config.FIRECRAWL_API_KEY.split(",")))
        valid_api_key = await get_valid_api_key(api_keys)
        if valid_api_key:
            logger.info(f"Using Firecrawl API: {valid_api_key[-5:]}")
            firecrawl_configs.append(
                {
                    "api_key": valid_api_key,
                    "api_url": Config.FIRECRAWL_SERVER,
                    "timeout": Config.FIRECRAWL_TIMEOUT,
                }
            )

    detail = "No Firecrawl Server"

    for config in firecrawl_configs:
        try:
            client = AsyncFirecrawl(
                api_url=config["api_url"], api_key=config["api_key"]
            )
            if client.v1 and url.endswith(".pdf") and not parse_pdf:
                result = await client.v1.scrape_url(
                    url=url,
                    formats=["markdown"],
                    parse_pdf=False,
                )
                if not result.success:
                    detail = result.error
                    continue
            else:
                result = await client.scrape(
                    url=url, formats=["markdown"], store_in_cache=True
                )

            logger.info(
                f"获取结果成功[{config['api_url']}] {(result.markdown or '')[:100]}"
            )
            content_type = "pdf" if is_base64(result.markdown) else "markdown"
            return FireCrawlSuccessResponse(
                type=content_type, content=result.markdown or ""
            )

        except Exception as e:
            logger.error(f"FireCrawl[{config['api_url']}] 网络请求错误: {str(e)}")
            detail = "Error performing crawl"

    raise Exception(detail)
