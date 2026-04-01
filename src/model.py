from typing import Any, Dict, List, Literal, Union

from pydantic import BaseModel, Field

# v2 API 响应模型 - 重新导出以保持向后兼容
from src.error_codes import (  # noqa: F401
    ConfigErrorResponse,
    ExternalServiceErrorResponse,
    FeatureDisabledResponse,
    FireCrawlConfigErrorResponse,
    FireCrawlDNSErrorResponse,
    FireCrawlFileTooLargeResponse,
    FireCrawlScrapeErrorResponse,
    InvalidLimitResponse,
    InvalidParamResponse,
    InvalidSourcesResponse,
    InternalErrorResponse,
    MissingParamResponse,
    PaperSearchPlatformErrorResponse,
    PaperSearchRateLimitResponse,
    PaperSearchTimeoutResponse,
    PatentSearchPlatformErrorResponse,
    PatentSearchRateLimitResponse,
    PatentSearchTimeoutResponse,
    QueryTooLongResponse,
    SuccessResponse,
    V2Response,
)

__all__ = [
    "V2Response",
    "SuccessResponse",
    # 客户端错误
    "InvalidParamResponse",
    "MissingParamResponse",
    "QueryTooLongResponse",
    "InvalidLimitResponse",
    "InvalidSourcesResponse",
    # 服务端错误
    "InternalErrorResponse",
    "ConfigErrorResponse",
    "FeatureDisabledResponse",
    # 外部服务错误
    "ExternalServiceErrorResponse",
    "FireCrawlConfigErrorResponse",
    "FireCrawlDNSErrorResponse",
    "FireCrawlFileTooLargeResponse",
    "FireCrawlScrapeErrorResponse",
    "PaperSearchPlatformErrorResponse",
    "PaperSearchTimeoutResponse",
    "PaperSearchRateLimitResponse",
    "PatentSearchPlatformErrorResponse",
    "PatentSearchTimeoutResponse",
    "PatentSearchRateLimitResponse",
]


class SerpAPISearchRequest(BaseModel):
    """SerpAPI 搜索请求模型"""

    q: str = Field(..., description="查询关键词")
    engine: str = Field(
        default="google",
        description="搜索引擎: 例如 google, google_light, google_patents",
    )
    page: int = Field(
        default=1,
        ge=1,
        description="页码，从1开始（不同搜索引擎对分页支持不同）",
    )
    limit: int | None = Field(
        default=10,
        ge=1,
        le=100,
        description="返回结果数量上限；当服务不支持单页设置时，会通过多次翻页获取；默认使用服务默认值",
    )
    # location: Optional[str] = Field(default=None, description="搜索位置")


class FireCrawlRequest(BaseModel):
    """FireCrawl 爬取请求模型"""

    url: str = Field(..., description="爬取的网址")
    parse_pdf: bool = Field(default=True, description="是否解析 PDF")


class WebSearchRequest(BaseModel):
    """WebSearch 搜索请求模型"""

    query: str = Field(..., description="搜索关键词")
    sources: list[str] | None = Field(
        default=["web", "news"],
        description="数据源列表，可选: web, news",
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=100,
        description="返回结果数量上限",
    )
    only_main_content: bool = Field(
        default=True,
        description="仅提取主要内容",
    )


class WebSearchResponse(BaseModel):
    """WebSearch 标准响应模型"""

    data: List[Dict[str, Any]] = Field(default_factory=list, description="搜索结果")
    code: int = Field(default=0, description="状态码: 0=成功, -1=失败")
    msg: str = Field(default="ok", description="响应消息")


class PaperSearchRequest(BaseModel):
    """学术搜索请求模型"""

    q: str = Field(..., description="查询关键词")
    platforms: List[str] = Field(
        default=[
            "OpenAlex",
            "SemanticScholar",
            "GoogleScholar",
            "arXiv",
            "PubMed",
            "Crossref",
            "InfoXMed",
        ],
        description="搜索平台列表；为空时使用默认平台（OpenAlex、SemanticScholar、GoogleScholar、arXiv、PubMed、Crossref、InfoXMed）",
    )
    final_limit: int | None = Field(
        default=10,
        ge=1,
        description="最终返回文献数（默认读取 PAPERSEARCH_FINAL_LIMIT；会被 PAPERSEARCH_FINAL_LIMIT_MAX 限制）",
    )
    summary_enabled: bool | None = Field(
        default=False,
        description="是否开启 AI 摘要生成 agent_remark（默认读取 PAPERSEARCH_SUMMARY_ENABLED）",
    )


class PatentSearchRequest(BaseModel):
    """专利搜索请求模型"""

    query: str = Field(..., description="搜索关键词")
    platforms: List[str] = Field(
        default=["google_patents", "lens"],
        description="搜索平台列表；为空时使用默认平台（google_patents、lens）",
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=50,
        description="返回结果数量",
    )
    enable_rerank: bool = Field(
        default=False,
        description="启用 LLM 重排序（默认关闭）",
    )
    enable_summary: bool = Field(
        default=False,
        description="启用中文摘要生成（默认关闭）",
    )


class PatentSearchResponse(BaseModel):
    """专利搜索响应模型"""

    success: bool
    data: List[Dict[str, Any]] = Field(default_factory=list)
    error: str = ""


class BaseResponse(BaseModel):
    """响应模型"""

    code: int = Field(default=200, description="状态码")
    msg: str = Field(default="ok", description="响应消息")


class SerpAPISuccessResponse(BaseModel):
    """成功响应模型"""

    data: Union[List[Dict[str, Any]], Dict[str, Any]] = Field(..., description="结果")


class SerpAPIErrorResponse(BaseModel):
    """错误响应模型"""

    data: Union[List[Dict[str, Any]], Dict[str, Any]] = Field(
        default=[], description="结果"
    )


class FireCrawlSuccessResponse(BaseModel):
    """成功响应模型"""

    type: Literal["pdf", "markdown"] = Field(..., description="结果类型")
    content: str = Field(..., description="结果内容")


class WebSearchResultItem(BaseModel):
    """WebSearch 搜索结果项"""

    url: str = Field(..., description="链接地址")
    title: str = Field(..., description="标题")
    markdown: str = Field("", description="Markdown 格式内容")
    summary: str = Field("", description="摘要")


class WebFetchRequest(BaseModel):
    """WebFetch 爬取请求模型"""

    url: str = Field(..., description="目标 URL")
    only_main_content: bool = Field(
        default=True,
        description="仅提取主要内容",
    )
    formats: list[str] | None = Field(
        default=["markdown", "summary"],
        description="输出格式列表，可选: markdown, summary, html",
    )


class WebFetchResultItem(BaseModel):
    """WebFetch 爬取结果项"""

    url: str = Field(..., description="原始 URL")
    title: str = Field("", description="页面标题")
    description: str = Field("", description="页面描述")
    markdown: str = Field("", description="Markdown 格式内容")
    summary: str = Field("", description="摘要")
    language: str = Field("", description="页面语言")


class PatentSearchResultItem(BaseModel):
    """PatentSearch 搜索结果项"""

    title: str = Field(..., description="专利标题")
    abstract: str = Field("", description="摘要")
    url: str = Field(..., description="落地页链接")
    patent_number: str = Field("", description="专利号")
    assignee: str = Field("", description="专利权人")
    filing_date: str = Field("", description="申请日期")
    publication_date: str = Field("", description="公开日期")
    agent_remark: str = Field("", description="中文摘要/相关性说明（若启用 LLM）")
    source_platform: str = Field(..., description="来源平台: google_patents | lens")


# v2 API 响应模型已迁移至 src/error_codes.py
# 从 error_codes 导入:
# - SuccessResponse
# - V2Response (基类)
# - 各种错误响应类
