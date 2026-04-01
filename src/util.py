import base64
import random
import re
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
from async_lru import alru_cache
from firecrawl import AsyncFirecrawl
from firecrawl.v2.types import PDFParser

from src.config import Config
from src.error_codes import (
    ERROR_MESSAGES,
    ErrorCode,
    FireCrawlConfigErrorResponse,
    FireCrawlDNSErrorResponse,
    FireCrawlFileTooLargeResponse,
    FireCrawlScrapeErrorResponse,
    SuccessResponse,
    V2Response,
)
from src.exceptions import FireCrawlError, SerpAPIError, V2APIError
from src.logger import logger
from src.model import FireCrawlSuccessResponse, WebFetchResultItem, WebSearchResultItem

SERPAPI_API_KEYS = Config.SERPAPI_API_KEY.split(",")
SERPER_API_KEYS = Config.SERPER_API_KEY.split(",")
FIRECRAWL_API_KEYS = Config.FIRECRAWL_API_KEY.split(",")
ENGINE_MAPS = {
    "google": "search",
    "google_light": "search",
    "google_scholar": "scholar",
    "google_patents": "patents",
}
# 常用浏览器 User-Agent 池
_USER_AGENTS = [
    # Chrome
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    # Firefox
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
    # Safari
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
    # Edge
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
]

# 中文字符 Unicode 范围（CJK 统一汉字）
_CHINESE_PATTERN = re.compile(
    r"[\u4e00-\u9fff\u3400-\u4dbf\U00020000-\U0002a6df\U0002a700-\U0002b73f"
    r"\U0002b740-\U0002b81f\U0002b820-\U0002ceaf\U0002f800-\U0002fa1f]"
)


def contains_chinese(text: str) -> bool:
    """检测文本是否包含中文字符"""
    return bool(_CHINESE_PATTERN.search(text))


@dataclass
class FireCrawlConfig:
    """Firecrawl 配置"""

    api_keys: list[str]
    api_url: str
    timeout: int


def is_base64(s: str, url_safe: bool = False) -> bool:
    """检查字符串是否为有效的 base64 编码"""
    if not s:
        return False

    # 处理URL安全版Base64（替换 `-`/`_` 为 `+`/`/`）
    if url_safe:
        s = s.replace("-", "+").replace("_", "/")

    # 长度必须是4的倍数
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


def is_pdf_url(url: str) -> bool:
    """检查 URL 是否指向 PDF 文件"""
    url_lower = url.lower()
    return (
        url_lower.endswith(".pdf")
        or url_lower.endswith(".pdf/")
        or ".pdf/" in url_lower
    )


def has_v1_client(client: AsyncFirecrawl) -> bool:
    """检查客户端是否支持 v1 API"""
    try:
        return client.v1 is not None
    except (AttributeError, TypeError):
        return False


def is_auth_error(error_msg: str) -> bool:
    """判断是否为认证错误"""
    if not error_msg:
        return False
    error_lower = error_msg.lower()
    return any(
        keyword in error_lower
        for keyword in [
            "unauthorized",
            "401",
            "invalid key",
            "authentication failed",
            "forbidden",
            "403",
        ]
    )


def remove_key_from_global(api_key: str) -> bool:
    """从全局列表中移除无效 Key（暂时禁用）"""
    # 暂时禁用 key 删除逻辑
    # global FIRECRAWL_API_KEYS
    # if api_key in FIRECRAWL_API_KEYS:
    #     FIRECRAWL_API_KEYS = [k for k in FIRECRAWL_API_KEYS if k != api_key]
    #     return True
    return False


def _get_random_headers() -> dict:
    """生成随机浏览器请求头"""
    return {
        "User-Agent": random.choice(_USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-US;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }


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
            except Exception:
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


async def download_pdf(url: str, timeout: float = 30.0) -> str:
    """
    下载 PDF 文件并返回 base64 编码的内容。
    如果 URL 指向的资源不是 PDF，则直接返回空字符串。
    """
    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            headers=_get_random_headers(),
            timeout=httpx.Timeout(timeout, connect=2.0),
        ) as client:
            try:
                head_resp = await client.head(url)
                head_resp.raise_for_status()
                content_type = head_resp.headers.get("Content-Type", "").lower()

                if content_type and not content_type.startswith("application/pdf"):
                    logger.debug(
                        f"HEAD 检测到非 PDF 类型，跳过下载: {content_type} ({url})"
                    )
                    return ""

            except httpx.RequestError as e:
                logger.debug(f"HEAD 请求失败，继续尝试下载: {url} ({e})")
            except httpx.HTTPStatusError as e:
                logger.debug(
                    f"HEAD 请求返回状态异常 {e.response.status_code}，继续尝试下载: {url}"
                )

            get_resp = await client.get(url)
            get_resp.raise_for_status()

            final_type = get_resp.headers.get("Content-Type", "").lower()
            if not final_type.startswith("application/pdf"):
                return ""

            return base64.b64encode(get_resp.content).decode("utf-8")

    except httpx.TimeoutException:
        logger.warning(f"下载 PDF 超时: {url}")
    except httpx.HTTPStatusError as e:
        logger.warning(f"下载 PDF HTTP 错误: {url} ({e.response.status_code})")
    except Exception as e:
        logger.error(f"下载 PDF 时发生未知错误: {url} ({e})")

    return ""


async def http_search(client, method, url, params=None, json=None):
    return await client.getattr(method)(url, params=params, json=json)


def _get_results_per_page(engine: str) -> int:
    """
    获取不同搜索引擎每页的默认结果数

    Args:
        engine: 搜索引擎名称

    Returns:
        每页结果数
    """
    if engine == "google_patents":
        return 10  # patents 支持 num 参数，默认每页10条
    # Google, Google_Light 等默认每页10条
    return 10


def _get_pagination_params(engine: str, page: int, results_per_page: int) -> dict:
    """
    根据搜索引擎类型返回对应的分页参数

    Args:
        engine: 搜索引擎名称
        page: 页码（从1开始）
        results_per_page: 每页结果数

    Returns:
        分页参数字典
    """
    if engine == "google_scholar":
        # Google Scholar 使用 start 和 num 参数
        return {"start": (page - 1) * results_per_page, "num": results_per_page}
    elif engine in ("google", "google_light"):
        # Google/Google_Light 使用 start 参数（0-based，每次递增10）
        return {"start": (page - 1) * 10}
    elif engine == "google_patents":
        # Patents 使用 page 和 num 参数
        return {"page": page, "num": results_per_page}
    else:
        # 默认使用 start 参数
        return {"start": (page - 1) * 10}


@alru_cache(maxsize=Config.STABLE_CACHE_MAXSIZE, ttl=Config.STABLE_CACHE_TTL)
async def stable_search(
    query: str, engine: str = "google", page: int = 1, limit: int | None = None
):
    """稳定的search，例如，文献search"""
    return await search_server(query, engine, page, limit)


@alru_cache(maxsize=Config.REALTIME_CACHE_MAXSIZE, ttl=Config.REALTIME_CACHE_TTL)
async def realtime_search(
    query: str, engine: str = "google", page: int = 1, limit: int | None = None
):
    """实时的search，例如，新闻等"""
    return await search_server(query, engine, page, limit)


async def search_server(
    query: str, engine: str = "google", page: int = 1, limit: int | None = None
):
    """搜索服务"""
    if Config.SEARCH_ENABLE == "SERPAPI":
        return await serpapi_search_util(
            query=query, engine=engine, page=page, limit=limit
        )
    elif Config.SEARCH_ENABLE == "SERPER":
        return await serper_search_util(
            query=query, engine=engine, page=page, limit=limit
        )
    else:
        logger.error(f"Not Suppor Search: {Config.SEARCH_ENABLE}")
        return {}


async def serpapi_search_util(
    query: str, engine: str = "google", page: int = 1, limit: int | None = None
) -> list:
    """
    SerpAPI 搜索工具函数

    Args:
        query: 搜索关键词
        engine: 搜索引擎 (google, google_light, google_patents 等)
        page: 页码，从1开始
        limit: 返回结果数量上限；若为 None 则使用服务默认值

    Returns:
        搜索结果列表

    Raises:
        Exception: 搜索失败时抛出异常
    """
    global SERPAPI_API_KEYS
    results_per_page = _get_results_per_page(engine)
    all_results = []

    # 计算需要调用多少页
    if limit is None:
        pages_to_fetch = 1
    else:
        pages_to_fetch = (limit + results_per_page - 1) // results_per_page

    api_key = SERPAPI_API_KEYS[0]
    for page_offset in range(pages_to_fetch):
        actual_page = page + page_offset
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=5.0)
        ) as client:
            params = {"q": query, "engine": engine}
            # 根据引擎类型设置分页参数
            params.update(_get_pagination_params(engine, actual_page, results_per_page))

            # 如果查询包含中文，添加中国地区参数
            if contains_chinese(query):
                params.update(
                    {
                        "location_requested": "China",
                        "location_used": "China",
                        "google_domain": "google.com",
                        "hl": "zh-cn",
                        "gl": "cn",
                    }
                )

            logger.info(
                f"正在使用 SerpAPI 搜索: {Config.SERPAPI_SERVER + '/search'} {params}"
            )
            params["api_key"] = api_key
            response = await client.get(
                Config.SERPAPI_SERVER + "/search", params=params
            )
            if response.status_code == 200:
                result = await response.json()
                page_results = result.get("organic_results", [])
                all_results.extend(page_results)

                # 如果已经获取足够结果或当前页结果为空，停止翻页
                if limit and len(all_results) >= limit:
                    return all_results[:limit]
                if not page_results:
                    return all_results

            else:
                logger.error(f"SerpAPI 错误: {response.status_code} - {response.text}")
                raise SerpAPIError(detail=f"HTTP {response.status_code}")

    # 如果成功获取了结果，返回它们
    if all_results:
        return all_results

    logger.error("SerpAPI KEYS EMPTY")
    raise SerpAPIError(detail="无可用服务")


async def serper_search_util(
    query: str, engine: str = "", page: int = 1, limit: int | None = None
) -> list:
    """
    Serper 搜索工具函数

    Args:
        query: 搜索关键词
        engine: 搜索引擎
        page: 页码，从1开始（Serper 每页固定10条）
        limit: 返回结果数量上限；若超过10条会多次翻页获取

    Returns:
        搜索结果列表

    Raises:
        Exception: 搜索失败时抛出异常
    """
    global SERPER_API_KEYS
    RESULTS_PER_PAGE = 10  # Serper 每页固定10条
    all_results = []

    # 计算需要调用多少页
    if limit is None:
        pages_to_fetch = 1
    else:
        pages_to_fetch = (limit + RESULTS_PER_PAGE - 1) // RESULTS_PER_PAGE

    api_key = SERPER_API_KEYS
    for page_offset in range(pages_to_fetch):
        actual_page = page + page_offset
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(60.0, connect=5.0)
        ) as client:
            url_path = ENGINE_MAPS.get(engine)
            if not url_path:
                logger.warning(f"New Engine For Serper: {engine}")
                url_path = engine.split("_")[-1]
            params = {"q": query, "page": actual_page}

            # 如果查询包含中文，添加中国地区参数
            if contains_chinese(query):
                params.update(
                    {
                        "gl": "cn",
                        "hl": "zh-cn",
                    }
                )

            logger.info(
                f"正在使用 Serper 搜索: {Config.SERPER_SERVER + f'/{url_path}'} {params}"
            )
            params["apiKey"] = api_key
            response = await client.get(
                Config.SERPER_SERVER + f"/{url_path}", params=params
            )

            if response.status_code == 200:
                result = response.json()
                page_results = convert_serper_to_serpapi(result.get("organic", []))
                all_results.extend(page_results)

                # 如果已经获取足够结果或当前页结果为空，停止翻页
                if limit and len(all_results) >= limit:
                    return all_results[:limit]
                if not page_results:
                    return all_results

            else:
                logger.error(f"Serper 错误: {response.status_code} - {response.text}")

    return all_results


@alru_cache(maxsize=Config.REALTIME_CACHE_MAXSIZE, ttl=Config.REALTIME_CACHE_TTL)
async def firecrawl_scrape_util(
    url: str,
    parse_pdf: bool = True,
) -> FireCrawlSuccessResponse:
    """
    使用 Firecrawl 爬取 URL 内容

    Args:
        url: 目标 URL
        parse_pdf: 是否解析 PDF（False 时返回 base64）

    Returns:
        FireCrawlSuccessResponse: 包含内容和类型

    Raises:
        Exception: 所有配置都失败时
    """
    global FIRECRAWL_API_KEYS

    # 缓存 URL 类型判断结果，避免多次调用
    is_pdf = is_pdf_url(url)

    # ========== 情况 1: 不解析 PDF，优先尝试直接下载 ==========
    if not parse_pdf and is_pdf:
        pdf_content = await download_pdf(url)
        if pdf_content:
            logger.info(f"直接下载 PDF 成功: {url}")
            return FireCrawlSuccessResponse(type="pdf", content=pdf_content)
        logger.debug(f"直接下载 PDF 失败，尝试 Firecrawl: {url}")

    # ========== 构建配置列表 ==========
    firecrawl_configs: list[FireCrawlConfig] = []

    # 解析优先级配置
    priority_order = [
        p.strip().upper()
        for p in Config.FIRECRAWL_PRIORITY.split(",")
        if p.strip().upper() in {"SELF", "CLOUD"}
    ]

    # 默认优先级（如果配置为空或无效）
    if not priority_order:
        priority_order = ["SELF", "CLOUD"]

    # 按优先级顺序添加配置
    for priority in priority_order:
        if priority == "SELF":
            # 本地部署服务器
            if Config.SELF_FIRECRAWL_SERVER:
                local_keys = list(
                    filter(None, Config.SELF_FIRECRAWL_API_KEY.split(","))
                )
                if local_keys:
                    firecrawl_configs.append(
                        FireCrawlConfig(
                            api_keys=local_keys,
                            api_url=Config.SELF_FIRECRAWL_SERVER,
                            timeout=Config.SELF_FIRECRAWL_TIMEOUT,
                        )
                    )
        elif priority == "CLOUD":
            # 云端 API
            if FIRECRAWL_API_KEYS and Config.FIRECRAWL_SERVER:
                api_keys = list(filter(None, FIRECRAWL_API_KEYS))
                if api_keys:
                    firecrawl_configs.append(
                        FireCrawlConfig(
                            api_keys=api_keys,
                            api_url=Config.FIRECRAWL_SERVER,
                            timeout=Config.FIRECRAWL_TIMEOUT,
                        )
                    )

    if not firecrawl_configs:
        raise FireCrawlError(detail="配置异常")

    # ========== 尝试各个配置 ==========
    custom_msg = "服务异常"

    for config_obj in firecrawl_configs:
        for api_key in config_obj.api_keys:
            try:
                client = AsyncFirecrawl(
                    api_url=config_obj.api_url,
                    api_key=api_key,
                )

                # 决定使用 v1 还是 v2
                use_v1_for_pdf = has_v1_client(client) and is_pdf and not parse_pdf

                if use_v1_for_pdf:
                    # v1: 获取原始 PDF (base64)
                    logger.debug(f"使用 v1 API 获取原始 PDF: {url}")
                    result = await client.v1.scrape_url(
                        url=url,
                        formats=["markdown"],
                        parse_pdf=False,
                    )
                else:
                    # v2: 标准爬取（包含 PDF 解析）
                    scrape_options = {
                        "formats": ["markdown"],
                        "only_main_content": True,
                        "store_in_cache": True,
                    }

                    # 如果是 PDF，使用 v2 的 PDFParser
                    if is_pdf:
                        scrape_options["parsers"] = [PDFParser(mode="auto")]
                    else:
                        scrape_options["exclude_tags"] = ["img", "a"]

                    logger.debug(f"使用 v2 API 爬取: {url}")
                    result = await client.scrape(url=url, **scrape_options)

                # 成功
                content = result.markdown or ""
                content_type = "pdf" if is_base64(content) else "markdown"

                logger.info(
                    f"爬取成功[{config_obj.api_url}] "
                    f"type={content_type}, length={len(content)}, "
                    f"preview={content[:50]}..."
                )

                return FireCrawlSuccessResponse(
                    type=content_type,
                    content=content,
                )

            except Exception as e:
                error_msg = str(e)

                # # 认证错误：剔除 Key 并继续尝试下一个
                # if is_auth_error(error_msg):
                #     key_suffix = api_key[-5:] if len(api_key) > 5 else "****"
                #     logger.warning(
                #         f"API Key 无效（异常），已剔除 [{key_suffix}]: {error_msg}"
                #     )
                #     remove_key_from_global(api_key)
                #     continue

                if "DNS resolution failed for hostname" in error_msg:
                    custom_msg = "地址异常"
                elif "File size exceeds" in error_msg:
                    file_size = (
                        error_msg.split("File size exceeds")[-1]
                        .split(". Firecrawl ")[0]
                        .strip()
                    )
                    custom_msg = f"文件大小超限制 {file_size}"
                logger.error(f"FireCrawl[{config_obj.api_url}] 网络错误: {error_msg}")
                continue

    # 所有配置都失败
    raise FireCrawlError(detail=custom_msg)


@alru_cache(maxsize=Config.REALTIME_CACHE_MAXSIZE, ttl=Config.REALTIME_CACHE_TTL)
async def web_search_util(
    query: str,
    sources: str = "web,news",
    limit: int = 10,
    only_main_content: bool = True,
    location: str | None = None,
) -> V2Response:
    """
    使用 Firecrawl 搜索 API 执行网络搜索（带缓存）

    Args:
        query: 搜索关键词
        sources: 数据源（逗号分隔字符串），可选: web, news
        limit: 返回结果数量上限
        only_main_content: 是否仅提取主要内容
        location: 搜索位置（如 "China"）

    Returns:
        V2Response: 标准响应格式 {"data": [...], "code": 0, "msg": "ok"}
    """
    # 构建配置列表
    firecrawl_configs: list[FireCrawlConfig] = []

    # 解析优先级配置
    priority_order = [
        p.strip().upper()
        for p in Config.FIRECRAWL_PRIORITY.split(",")
        if p.strip().upper() in {"SELF", "CLOUD"}
    ]

    # 默认优先级
    if not priority_order:
        priority_order = ["SELF", "CLOUD"]

    # 按优先级顺序添加配置
    for priority in priority_order:
        if priority == "SELF":
            if Config.SELF_FIRECRAWL_SERVER:
                local_keys = list(
                    filter(None, Config.SELF_FIRECRAWL_API_KEY.split(","))
                )
                if local_keys:
                    firecrawl_configs.append(
                        FireCrawlConfig(
                            api_keys=local_keys,
                            api_url=Config.SELF_FIRECRAWL_SERVER,
                            timeout=Config.SELF_FIRECRAWL_TIMEOUT,
                        )
                    )
        elif priority == "CLOUD":
            if FIRECRAWL_API_KEYS and Config.FIRECRAWL_SERVER:
                api_keys = list(filter(None, FIRECRAWL_API_KEYS))
                if api_keys:
                    firecrawl_configs.append(
                        FireCrawlConfig(
                            api_keys=api_keys,
                            api_url=Config.FIRECRAWL_SERVER,
                            timeout=Config.FIRECRAWL_TIMEOUT,
                        )
                    )

    if not firecrawl_configs:
        raise V2APIError(
            code=ErrorCode.FIRECRAWL_CONFIG_ERROR,
            msg=ERROR_MESSAGES[ErrorCode.FIRECRAWL_CONFIG_ERROR],
        )

    # 将字符串 sources 转换为列表
    sources_list = [s.strip() for s in sources.split(",") if s.strip()]
    if not sources_list:
        sources_list = ["web"]

    # 尝试各个配置
    custom_msg = "服务异常"

    for config_obj in firecrawl_configs:
        for api_key in config_obj.api_keys:
            try:
                # 构建请求 URL
                api_url = f"{config_obj.api_url.rstrip('/')}/v2/search"

                # 构建请求体
                payload = {
                    "query": query,
                    "sources": sources_list,
                    "categories": [],
                    "limit": limit,
                    "scrapeOptions": {
                        "onlyMainContent": only_main_content,
                        "excludeTags": ["img", "a"],
                        "formats": ["markdown", "summary"],
                        "parsers": ["pdf"],
                    },
                }

                # 如果指定了 location，添加到请求体
                if location:
                    payload["location"] = location
                # 如果查询包含中文，默认使用中国地区
                elif contains_chinese(query):
                    payload["location"] = "China"

                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                }

                logger.info(
                    f"使用 Firecrawl 搜索: query={query}, sources={sources_list}, "
                    f"limit={limit}, url={api_url}"
                )

                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(300.0, connect=10.0)
                ) as client:
                    response = await client.post(
                        api_url, json=payload, headers=headers
                    )
                    response.raise_for_status()
                    result = response.json()

                # 解析响应数据
                # 响应格式: {"success": true, "data": {"web": [...], "news": [...]}}
                if not result.get("success"):
                    raise V2APIError(
                        code=ErrorCode.FIRECRAWL_SCRAPE_ERROR,
                        msg=result.get("error", "搜索失败"),
                    )

                data = result.get("data", {})
                combined_data = []

                # 提取 web 结果
                for item in data.get("web", []):
                    combined_data.append(item)
                # 提取 news 结果
                for item in data.get("news", []):
                    combined_data.append(item)

                logger.info(f"搜索成功，结果数: {len(combined_data)}")

                # 统一处理结果格式
                result_data = []
                for item in combined_data:
                    # 检查是否包含完整内容（有 markdown 或 summary 字段）
                    has_markdown = "markdown" in item and item["markdown"]
                    has_summary = "summary" in item and item["summary"]

                    if has_markdown or has_summary:
                        # Document 类型：包含完整内容
                        result_data.append(
                            WebSearchResultItem(
                                url=item.get("url", ""),
                                title=item.get("title", ""),
                                markdown=item.get("markdown", ""),
                                summary=item.get("summary", ""),
                            ).model_dump()
                        )
                    else:
                        # SearchResultWeb/News 类型：只有描述
                        result_data.append(
                            WebSearchResultItem(
                                url=item.get("url", ""),
                                title=item.get("title", ""),
                                markdown="",
                                summary=item.get("description", "")
                                or item.get("snippet", ""),
                            ).model_dump()
                        )

                return SuccessResponse(data=result_data)

            except httpx.HTTPStatusError as e:
                error_msg = str(e)
                logger.error(f"FireCrawl[{config_obj.api_url}] HTTP 错误: {error_msg}")

                if e.response.status_code == 404:
                    custom_msg = "地址异常"
                elif e.response.status_code == 413:
                    custom_msg = "文件大小超限制"
                continue

            except httpx.ConnectError as e:
                logger.error(f"FireCrawl[{config_obj.api_url}] 连接错误: {e}")
                custom_msg = "地址异常"
                continue

            except httpx.TimeoutException as e:
                logger.error(f"FireCrawl[{config_obj.api_url}] 超时: {e}")
                custom_msg = "服务超时"
                continue

            except V2APIError:
                raise

            except Exception as e:
                error_msg = str(e)
                logger.error(f"FireCrawl[{config_obj.api_url}] 搜索错误: {error_msg}")
                continue

    # 所有配置都失败
    raise V2APIError(
        code=ErrorCode.FIRECRAWL_SCRAPE_ERROR,
        msg=custom_msg,
    )


@alru_cache(maxsize=Config.REALTIME_CACHE_MAXSIZE, ttl=Config.REALTIME_CACHE_TTL)
async def web_fetch_util(
    url: str,
    only_main_content: bool = True,
    formats: str = "markdown,summary",
) -> V2Response:
    """
    使用 Firecrawl v2 Scrape API 爬取指定 URL 内容（带缓存）

    Args:
        url: 目标 URL
        only_main_content: 是否仅提取主要内容
        formats: 输出格式（逗号分隔字符串），可选: markdown, summary, html

    Returns:
        V2Response: 标准响应格式 {"data": [...], "code": 0, "msg": "ok"}

    Raises:
        V2APIError: 爬取失败时抛出
    """
    # 构建配置列表
    firecrawl_configs: list[FireCrawlConfig] = []

    priority_order = [
        p.strip().upper()
        for p in Config.FIRECRAWL_PRIORITY.split(",")
        if p.strip().upper() in {"SELF", "CLOUD"}
    ]
    if not priority_order:
        priority_order = ["SELF", "CLOUD"]

    for priority in priority_order:
        if priority == "SELF":
            if Config.SELF_FIRECRAWL_SERVER:
                local_keys = list(
                    filter(None, Config.SELF_FIRECRAWL_API_KEY.split(","))
                )
                if local_keys:
                    firecrawl_configs.append(
                        FireCrawlConfig(
                            api_keys=local_keys,
                            api_url=Config.SELF_FIRECRAWL_SERVER,
                            timeout=Config.SELF_FIRECRAWL_TIMEOUT,
                        )
                    )
        elif priority == "CLOUD":
            if FIRECRAWL_API_KEYS and Config.FIRECRAWL_SERVER:
                api_keys = list(filter(None, FIRECRAWL_API_KEYS))
                if api_keys:
                    firecrawl_configs.append(
                        FireCrawlConfig(
                            api_keys=api_keys,
                            api_url=Config.FIRECRAWL_SERVER,
                            timeout=Config.FIRECRAWL_TIMEOUT,
                        )
                    )

    if not firecrawl_configs:
        raise V2APIError(
            code=ErrorCode.FIRECRAWL_CONFIG_ERROR,
            msg=ERROR_MESSAGES[ErrorCode.FIRECRAWL_CONFIG_ERROR],
        )

    # 解析 formats
    formats_list = [f.strip() for f in formats.split(",") if f.strip()]
    if not formats_list:
        formats_list = ["markdown", "summary"]

    custom_msg = "服务异常"

    for config_obj in firecrawl_configs:
        for api_key in config_obj.api_keys:
            try:
                api_url = f"{config_obj.api_url.rstrip('/')}/v2/scrape"

                payload: dict = {
                    "url": url,
                    "onlyMainContent": only_main_content,
                    "excludeTags": ["img", "a"],
                    "formats": formats_list,
                }

                # PDF URL 使用 PDF 解析器
                if is_pdf_url(url):
                    payload["parsers"] = ["pdf"]

                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                }

                logger.info(f"使用 Firecrawl v2 Scrape: url={url}, formats={formats_list}")

                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(300.0, connect=10.0)
                ) as client:
                    response = await client.post(
                        api_url, json=payload, headers=headers
                    )
                    response.raise_for_status()
                    result = response.json()

                if not result.get("success"):
                    raise V2APIError(
                        code=ErrorCode.FIRECRAWL_SCRAPE_ERROR,
                        msg=result.get("error", "爬取失败"),
                    )

                data = result.get("data", {})
                metadata = data.get("metadata", {})

                result_item = WebFetchResultItem(
                    url=metadata.get("sourceURL", url),
                    title=metadata.get("title", ""),
                    description=metadata.get("description", ""),
                    markdown=data.get("markdown", ""),
                    summary=data.get("summary", ""),
                    language=metadata.get("language", ""),
                )

                logger.info(
                    f"爬取成功: title={result_item.title[:30]}, "
                    f"markdown_len={len(result_item.markdown)}"
                )

                return SuccessResponse(data=[result_item.model_dump()])

            except httpx.HTTPStatusError as e:
                error_msg = str(e)
                logger.error(f"FireCrawl[{config_obj.api_url}] HTTP 错误: {error_msg}")

                if e.response.status_code == 404:
                    custom_msg = "地址异常"
                elif e.response.status_code == 413:
                    custom_msg = "文件大小超限制"
                continue

            except httpx.ConnectError as e:
                logger.error(f"FireCrawl[{config_obj.api_url}] 连接错误: {e}")
                custom_msg = "地址异常"
                continue

            except httpx.TimeoutException as e:
                logger.error(f"FireCrawl[{config_obj.api_url}] 超时: {e}")
                custom_msg = "服务超时"
                continue

            except V2APIError:
                raise

            except Exception as e:
                error_msg = str(e)
                logger.error(f"FireCrawl[{config_obj.api_url}] 爬取错误: {error_msg}")
                continue

    raise V2APIError(
        code=ErrorCode.FIRECRAWL_SCRAPE_ERROR,
        msg=custom_msg,
    )
