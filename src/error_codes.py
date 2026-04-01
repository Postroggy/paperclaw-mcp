"""v2 API 错误码系统和预封装响应类

定义了标准的错误码和对应的响应模型，简化 API 端点的错误处理。
"""

from enum import IntEnum
from typing import Any, Dict, List, Union

from pydantic import BaseModel


class ErrorCode(IntEnum):
    """错误码定义

    错误码分类：
    - 0: 成功
    - 1xxx: 客户端错误
    - 2xxx: 服务端错误
    - 3xxx: 外部服务错误
      - 34xx: FireCrawl 相关
      - 35xx: PaperSearch 相关
      - 36xx: PatentSearch 相关
    """

    SUCCESS = 0

    # 客户端错误 (1xxx)
    INVALID_PARAM = 1001
    MISSING_PARAM = 1002
    QUERY_TOO_LONG = 1003
    INVALID_LIMIT = 1004
    INVALID_SOURCES = 1005

    # 服务端错误 (2xxx)
    INTERNAL_ERROR = 2001
    CONFIG_ERROR = 2002
    FEATURE_DISABLED = 2003

    # 外部服务错误 (3xxx)
    EXTERNAL_SERVICE_ERROR = 3001

    # FireCrawl (34xx)
    FIRECRAWL_API_KEY_INVALID = 3401
    FIRECRAWL_TIMEOUT = 3402
    FIRECRAWL_RATE_LIMIT = 3403
    FIRECRAWL_FILE_TOO_LARGE = 3404
    FIRECRAWL_DNS_ERROR = 3405
    FIRECRAWL_SCRAPE_ERROR = 3406
    FIRECRAWL_CONFIG_ERROR = 3407

    # PaperSearch (35xx)
    PAPER_SEARCH_PLATFORM_ERROR = 3501
    PAPER_SEARCH_TIMEOUT = 3502
    PAPER_SEARCH_RATE_LIMIT = 3503

    # PatentSearch (36xx)
    PATENT_SEARCH_PLATFORM_ERROR = 3601
    PATENT_SEARCH_TIMEOUT = 3602
    PATENT_SEARCH_RATE_LIMIT = 3603


ERROR_MESSAGES: Dict[ErrorCode, str] = {
    ErrorCode.SUCCESS: "ok",
    ErrorCode.INVALID_PARAM: "参数无效",
    ErrorCode.MISSING_PARAM: "缺少必需参数",
    ErrorCode.QUERY_TOO_LONG: "查询字符串过长",
    ErrorCode.INVALID_LIMIT: "limit 参数超出范围",
    ErrorCode.INVALID_SOURCES: "sources 参数无效",
    ErrorCode.INTERNAL_ERROR: "服务器内部错误",
    ErrorCode.CONFIG_ERROR: "配置错误",
    ErrorCode.FEATURE_DISABLED: "功能未启用",
    ErrorCode.EXTERNAL_SERVICE_ERROR: "外部服务调用失败",
    ErrorCode.FIRECRAWL_API_KEY_INVALID: "FireCrawl Key 无效",
    ErrorCode.FIRECRAWL_TIMEOUT: "FireCrawl 超时",
    ErrorCode.FIRECRAWL_RATE_LIMIT: "FireCrawl 请求过频",
    ErrorCode.FIRECRAWL_FILE_TOO_LARGE: "文件大小超限",
    ErrorCode.FIRECRAWL_DNS_ERROR: "DNS 解析失败",
    ErrorCode.FIRECRAWL_SCRAPE_ERROR: "网页爬取失败",
    ErrorCode.FIRECRAWL_CONFIG_ERROR: "FireCrawl 配置错误",
    ErrorCode.PAPER_SEARCH_PLATFORM_ERROR: "文献搜索平台错误",
    ErrorCode.PAPER_SEARCH_TIMEOUT: "文献搜索超时",
    ErrorCode.PAPER_SEARCH_RATE_LIMIT: "文献搜索请求过频",
    ErrorCode.PATENT_SEARCH_PLATFORM_ERROR: "专利搜索平台错误",
    ErrorCode.PATENT_SEARCH_TIMEOUT: "专利搜索超时",
    ErrorCode.PATENT_SEARCH_RATE_LIMIT: "专利搜索请求过频",
}


class V2Response(BaseModel):
    """v2 API 标准响应基类"""

    code: int = ErrorCode.SUCCESS
    msg: str = ERROR_MESSAGES[ErrorCode.SUCCESS]
    data: Union[List[Dict[str, Any]], Dict[str, Any]] = []


# ========== 成功响应 ==========


class SuccessResponse(V2Response):
    """成功响应

    Args:
        data: 响应数据列表

    Example:
        return SuccessResponse(data=[{"url": "...", "title": "..."}])
    """

    code: int = ErrorCode.SUCCESS
    msg: str = ERROR_MESSAGES[ErrorCode.SUCCESS]

    def __init__(self, data: List[Dict[str, Any]] | None = None, **kwargs):
        super().__init__(
            code=ErrorCode.SUCCESS,
            msg=ERROR_MESSAGES[ErrorCode.SUCCESS],
            data=data or [],
            **kwargs,
        )


class WebFetchSuccessResponse(V2Response):
    """WebFetch 成功响应（data 为单个对象）

    Args:
        data: 响应数据字典

    Example:
        return WebFetchSuccessResponse(data={"url": "...", "title": "..."})
    """

    code: int = ErrorCode.SUCCESS
    msg: str = ERROR_MESSAGES[ErrorCode.SUCCESS]

    def __init__(self, data: Dict[str, Any] | None = None, **kwargs):
        super().__init__(
            code=ErrorCode.SUCCESS,
            msg=ERROR_MESSAGES[ErrorCode.SUCCESS],
            data=data or {},
            **kwargs,
        )


# ========== 客户端错误响应 ==========


class InvalidParamResponse(V2Response):
    """参数无效响应"""

    code: int = ErrorCode.INVALID_PARAM
    msg: str = ERROR_MESSAGES[ErrorCode.INVALID_PARAM]


class MissingParamResponse(V2Response):
    """缺少必需参数响应"""

    code: int = ErrorCode.MISSING_PARAM
    msg: str = ERROR_MESSAGES[ErrorCode.MISSING_PARAM]


class QueryTooLongResponse(V2Response):
    """查询字符串过长响应"""

    code: int = ErrorCode.QUERY_TOO_LONG
    msg: str = ERROR_MESSAGES[ErrorCode.QUERY_TOO_LONG]


class InvalidLimitResponse(V2Response):
    """limit 参数超出范围响应"""

    code: int = ErrorCode.INVALID_LIMIT
    msg: str = ERROR_MESSAGES[ErrorCode.INVALID_LIMIT]


class InvalidSourcesResponse(V2Response):
    """sources 参数无效响应"""

    code: int = ErrorCode.INVALID_SOURCES
    msg: str = ERROR_MESSAGES[ErrorCode.INVALID_SOURCES]


# ========== 服务端错误响应 ==========


class InternalErrorResponse(V2Response):
    """服务器内部错误响应"""

    code: int = ErrorCode.INTERNAL_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.INTERNAL_ERROR]


class ConfigErrorResponse(V2Response):
    """配置错误响应"""

    code: int = ErrorCode.CONFIG_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.CONFIG_ERROR]


class FeatureDisabledResponse(V2Response):
    """功能未启用响应"""

    code: int = ErrorCode.FEATURE_DISABLED
    msg: str = ERROR_MESSAGES[ErrorCode.FEATURE_DISABLED]


# ========== 外部服务错误响应 ==========


class ExternalServiceErrorResponse(V2Response):
    """外部服务调用失败响应"""

    code: int = ErrorCode.EXTERNAL_SERVICE_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.EXTERNAL_SERVICE_ERROR]


class FireCrawlConfigErrorResponse(V2Response):
    """FireCrawl 配置错误响应"""

    code: int = ErrorCode.FIRECRAWL_CONFIG_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.FIRECRAWL_CONFIG_ERROR]


class FireCrawlDNSErrorResponse(V2Response):
    """DNS 解析失败响应"""

    code: int = ErrorCode.FIRECRAWL_DNS_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.FIRECRAWL_DNS_ERROR]


class FireCrawlFileTooLargeResponse(V2Response):
    """文件大小超限响应"""

    code: int = ErrorCode.FIRECRAWL_FILE_TOO_LARGE
    msg: str = ERROR_MESSAGES[ErrorCode.FIRECRAWL_FILE_TOO_LARGE]


class FireCrawlScrapeErrorResponse(V2Response):
    """网页爬取失败响应"""

    code: int = ErrorCode.FIRECRAWL_SCRAPE_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.FIRECRAWL_SCRAPE_ERROR]


class PaperSearchPlatformErrorResponse(V2Response):
    """文献搜索平台错误响应"""

    code: int = ErrorCode.PAPER_SEARCH_PLATFORM_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.PAPER_SEARCH_PLATFORM_ERROR]


class PaperSearchTimeoutResponse(V2Response):
    """文献搜索超时响应"""

    code: int = ErrorCode.PAPER_SEARCH_TIMEOUT
    msg: str = ERROR_MESSAGES[ErrorCode.PAPER_SEARCH_TIMEOUT]


class PaperSearchRateLimitResponse(V2Response):
    """文献搜索请求过频响应"""

    code: int = ErrorCode.PAPER_SEARCH_RATE_LIMIT
    msg: str = ERROR_MESSAGES[ErrorCode.PAPER_SEARCH_RATE_LIMIT]


class PatentSearchPlatformErrorResponse(V2Response):
    """专利搜索平台错误响应"""

    code: int = ErrorCode.PATENT_SEARCH_PLATFORM_ERROR
    msg: str = ERROR_MESSAGES[ErrorCode.PATENT_SEARCH_PLATFORM_ERROR]


class PatentSearchTimeoutResponse(V2Response):
    """专利搜索超时响应"""

    code: int = ErrorCode.PATENT_SEARCH_TIMEOUT
    msg: str = ERROR_MESSAGES[ErrorCode.PATENT_SEARCH_TIMEOUT]


class PatentSearchRateLimitResponse(V2Response):
    """专利搜索请求过频响应"""

    code: int = ErrorCode.PATENT_SEARCH_RATE_LIMIT
    msg: str = ERROR_MESSAGES[ErrorCode.PATENT_SEARCH_RATE_LIMIT]
