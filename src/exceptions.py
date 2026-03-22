"""
自定义异常类模块

基于 HTTPException 的业务异常，自动返回 {"detail": message} 格式。
"""

from fastapi import HTTPException


class APIError(HTTPException):
    """API 异常基类"""

    def __init__(self, status_code: int, detail: str):
        super().__init__(status_code=status_code, detail=detail)


class ValidationError(APIError):
    """参数验证错误 (400)"""

    def __init__(self, detail: str):
        super().__init__(status_code=400, detail=detail)


class NotFoundError(APIError):
    """资源未找到错误 (404)"""

    def __init__(self, detail: str = "资源未找到"):
        super().__init__(status_code=404, detail=detail)


class ServiceUnavailableError(APIError):
    """服务不可用错误 (503)"""

    def __init__(self, detail: str = "服务暂不可用"):
        super().__init__(status_code=503, detail=detail)


class FeatureDisabledError(ServiceUnavailableError):
    """功能未启用错误 (503)"""

    def __init__(self, feature: str = "该功能"):
        super().__init__(detail=f"{feature}未启用")


# 外部服务错误


class ExternalServiceError(APIError):
    """外部服务调用错误 (502)"""

    def __init__(self, service: str, detail: str = ""):
        message = f"{service}服务调用失败"
        full_detail = f"{message}: {detail}" if detail else message
        super().__init__(status_code=502, detail=full_detail)


class SerpAPIError(ExternalServiceError):
    """SerpAPI 搜索错误"""

    def __init__(self, detail: str = ""):
        super().__init__(service="信息检索", detail=detail)


class FireCrawlError(ExternalServiceError):
    """FireCrawl 爬取错误"""

    def __init__(self, detail: str = ""):
        super().__init__(service="内容抓取", detail=detail)


class PaperSearchError(ExternalServiceError):
    """文献搜索错误"""

    def __init__(self, detail: str = ""):
        super().__init__(service="文献检索", detail=detail)


class PatentSearchError(ExternalServiceError):
    """专利搜索错误"""

    def __init__(self, detail: str = ""):
        super().__init__(service="专利检索", detail=detail)


# v2 API 业务异常


class V2APIError(APIError):
    """v2 API 业务异常，携带错误码

    用于 api_v2 接口的错误处理，异常会被中间件捕获并返回 v2 格式响应：
    {"code": xxx, "msg": "xxx", "data": []}

    注意：api_v2 接口统一返回 HTTP 200，通过业务 code 区分成功/失败。

    Args:
        code: 错误码（来自 ErrorCode 枚举）
        msg: 错误消息
    """

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        # HTTP 状态码固定为 200，通过业务 code 区分成功/失败
        super().__init__(status_code=200, detail=msg)
