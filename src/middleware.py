"""
中间件模块

提供全局错误处理、请求日志等中间件功能。
"""

import time
import traceback

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.exceptions import V2APIError
from src.logger import logger


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """
    全局错误处理中间件

    捕获未预期的异常，统一返回 {"detail": "服务器内部错误"}。
    HTTPException 直接返回其原始响应。
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except V2APIError as e:
            # v2 API 业务异常，返回 {code, msg, data: []}
            logger.warning(
                f"V2APIError: method={request.method} path={request.url.path} "
                f"code={e.code} msg={e.msg}"
            )
            return JSONResponse(
                status_code=e.status_code,
                content={"code": e.code, "msg": e.msg, "data": []},
            )
        except HTTPException as e:
            # HTTPException 记录日志后返回其状态码和详情
            logger.warning(
                f"HTTPException: method={request.method} path={request.url.path} "
                f"status={e.status_code} detail={e.detail}"
            )
            return JSONResponse(
                status_code=e.status_code,
                content={"detail": e.detail},
            )
        except RequestValidationError as e:
            return self._handle_validation_error(request, e)
        except Exception as e:
            return self._handle_unexpected_error(request, e)

    def _handle_validation_error(
        self, request: Request, error: RequestValidationError
    ) -> JSONResponse:
        """处理请求参数验证错误"""
        logger.warning(
            f"参数验证错误: method={request.method} path={request.url.path} errors={error.errors()}"
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": "请求参数验证失败"},
        )

    def _handle_unexpected_error(
        self, request: Request, error: Exception
    ) -> JSONResponse:
        """处理未预期的异常"""
        logger.error(
            f"未处理异常: method={request.method} path={request.url.path} "
            f"error_type={type(error).__name__} error_msg={error}\n{traceback.format_exc()}"
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "服务器内部错误"},
        )


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    请求日志中间件

    记录所有请求的基本信息和耗时。
    """

    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()

        logger.info(
            f"请求: method={request.method} path={request.url.path} "
            f"client={request.client.host if request.client else 'unknown'}"
        )

        response = await call_next(request)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            f"响应: method={request.method} path={request.url.path} "
            f"status={response.status_code} 耗时={elapsed_ms:.2f}ms"
        )

        return response
