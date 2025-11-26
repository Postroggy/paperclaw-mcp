from typing import Any, Dict, List, Literal, Union

from pydantic import BaseModel, Field


class SerpAPISearchRequest(BaseModel):
    """SerpAPI 搜索请求模型"""

    q: str = Field(..., description="查询关键词")
    engine: str = Field(
        default="google",
        description="搜索引擎: 例如 google, google_light, google_patents",
    )
    # location: Optional[str] = Field(default=None, description="搜索位置")


class FireCrawlRequest(BaseModel):
    """FireCrawl 爬取请求模型"""

    url: str = Field(..., description="爬取的网址")
    parse_pdf: bool = Field(default=False, description="是否解析 PDF")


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
