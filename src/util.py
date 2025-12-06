import asyncio
import base64
import random
import re

import httpx
from firecrawl import AsyncFirecrawl

from src.config import Config
from src.logger import logger
from src.model import FireCrawlSuccessResponse


SERPAPI_API_KEYS = Config.SERPAPI_API_KEY.split(",")
FIRECRAWL_API_KEYS = Config.FIRECRAWL_API_KEY.split(",")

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


async def serpapi_search_util(query: str, engine: str = "google") -> list:
    global SERPAPI_API_KEYS
    while SERPAPI_API_KEYS:
        api_key = SERPAPI_API_KEYS[0]
        async with httpx.AsyncClient() as client:
            params = {"q": query, "engine": engine, "api_key": api_key}

            logger.info(f"正在使用 SerpAPI 搜索: {Config.SERPAPI_SERVER + '/search'}")
            response = await client.get(Config.SERPAPI_SERVER + "/search", params=params)

            if response.status_code == 200:
                result = response.json()
                return result.get("organic_results", [])
            else:
                if response.status_code == 429 and 'Your account has run out of searches' in response.text:
                    SERPAPI_API_KEYS = SERPAPI_API_KEYS[1:]
                    logger.error(f"SerpAPI Key Out of searches :{api_key[:5]}...{api_key[-5:]}")
                    continue

                logger.error(f"SerpAPI 错误: {response.status_code} - {response.text}")
                raise Exception(f"SerpAPI error: {response.status_code} - {response.text}")

    logger.error(f"SerpAPI KEYS EMPTY")
    raise Exception(f"SerpAPI Error")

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
