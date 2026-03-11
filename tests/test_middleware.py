"""测试 src.middleware 模块"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.exceptions import ValidationError as CustomValidationError
from src.middleware import ErrorHandlingMiddleware, LoggingMiddleware


class TestErrorHandlingMiddleware:
    """测试 ErrorHandlingMiddleware"""

    @pytest.fixture
    def mock_app(self):
        """模拟 ASGI 应用"""
        return AsyncMock()

    @pytest.fixture
    def middleware(self, mock_app):
        """创建中间件实例"""
        return ErrorHandlingMiddleware(mock_app)

    @pytest.fixture
    def mock_request(self):
        """模拟请求"""
        request = MagicMock(spec=Request)
        request.method = "POST"
        request.url = MagicMock()
        request.url.path = "/api/test"
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        return request

    async def test_normal_request(self, middleware, mock_request):
        """测试正常请求通过"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        result = await middleware.dispatch(mock_request, call_next)

        assert result == mock_response
        call_next.assert_called_once_with(mock_request)

    async def test_http_exception_caught(self, middleware, mock_request):
        """测试 HTTPException 被中间件捕获"""
        http_exception = HTTPException(status_code=404, detail="未找到")
        call_next = AsyncMock(side_effect=http_exception)

        result = await middleware.dispatch(mock_request, call_next)

        # HTTPException 返回其原始状态码和详情
        assert isinstance(result, JSONResponse)
        assert result.status_code == 404
        body = _get_json_body(result)
        assert body["detail"] == "未找到"

    async def test_validation_error(self, middleware, mock_request):
        """测试 RequestValidationError 处理"""
        errors = [{"loc": ("body", "q"), "msg": "field required", "type": "value_error"}]
        validation_error = RequestValidationError(errors)
        call_next = AsyncMock(side_effect=validation_error)

        result = await middleware.dispatch(mock_request, call_next)

        assert isinstance(result, JSONResponse)
        assert result.status_code == 422
        body = _get_json_body(result)
        assert "detail" in body
        assert body["detail"] == "请求参数验证失败"

    async def test_unexpected_exception(self, middleware, mock_request):
        """测试未预期的异常处理"""
        unexpected_error = ValueError("意外的错误")
        call_next = AsyncMock(side_effect=unexpected_error)

        result = await middleware.dispatch(mock_request, call_next)

        assert isinstance(result, JSONResponse)
        assert result.status_code == 500
        body = _get_json_body(result)
        assert body["detail"] == "服务器内部错误"

    async def test_custom_api_exception(self, middleware, mock_request):
        """测试自定义 APIException（继承 HTTPException）"""
        custom_error = CustomValidationError(detail="参数验证失败")
        call_next = AsyncMock(side_effect=custom_error)

        # 自定义异常继承 HTTPException，返回其状态码
        result = await middleware.dispatch(mock_request, call_next)

        assert isinstance(result, JSONResponse)
        assert result.status_code == 400  # ValidationError 的状态码
        body = _get_json_body(result)
        assert body["detail"] == "参数验证失败"

    @patch("src.middleware.logger")
    async def test_validation_error_logged(
        self, mock_logger, middleware, mock_request
    ):
        """测试验证错误被记录"""
        errors = [{"loc": ("body", "q"), "msg": "field required"}]
        validation_error = RequestValidationError(errors)
        call_next = AsyncMock(side_effect=validation_error)

        await middleware.dispatch(mock_request, call_next)

        mock_logger.warning.assert_called_once()
        call_args = mock_logger.warning.call_args
        assert "参数验证错误" in str(call_args)

    @patch("src.middleware.logger")
    async def test_unexpected_error_logged(
        self, mock_logger, middleware, mock_request
    ):
        """测试未预期错误被记录"""
        unexpected_error = RuntimeError("测试错误")
        call_next = AsyncMock(side_effect=unexpected_error)

        await middleware.dispatch(mock_request, call_next)

        mock_logger.error.assert_called_once()
        call_args = mock_logger.error.call_args
        assert "未处理异常" in str(call_args)
        assert "RuntimeError" in str(call_args)


class TestLoggingMiddleware:
    """测试 LoggingMiddleware"""

    @pytest.fixture
    def mock_app(self):
        """模拟 ASGI 应用"""
        return AsyncMock()

    @pytest.fixture
    def middleware(self, mock_app):
        """创建中间件实例"""
        return LoggingMiddleware(mock_app)

    @pytest.fixture
    def mock_request(self):
        """模拟请求"""
        request = MagicMock(spec=Request)
        request.method = "GET"
        request.url = MagicMock()
        request.url.path = "/api/test"
        request.client = MagicMock()
        request.client.host = "192.168.1.1"
        return request

    @patch("src.middleware.logger")
    async def test_request_logged(self, mock_logger, middleware, mock_request):
        """测试请求被记录"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        await middleware.dispatch(mock_request, call_next)

        # 验证日志被调用两次（请求和响应）
        assert mock_logger.info.call_count == 2

        # 验证第一次日志是请求日志
        first_call = mock_logger.info.call_args_list[0]
        assert "请求" in str(first_call)

    @patch("src.middleware.logger")
    async def test_response_logged(self, mock_logger, middleware, mock_request):
        """测试响应被记录"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        await middleware.dispatch(mock_request, call_next)

        # 验证第二次日志是响应日志
        second_call = mock_logger.info.call_args_list[1]
        assert "响应" in str(second_call)

    @patch("src.middleware.logger")
    async def test_no_client_host(self, mock_logger, middleware, mock_request):
        """测试没有 client 信息的情况"""
        mock_request.client = None
        mock_response = MagicMock()
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        await middleware.dispatch(mock_request, call_next)

        first_call = mock_logger.info.call_args_list[0]
        assert "unknown" in str(first_call)


def _get_json_body(response: JSONResponse) -> dict:
    """辅助函数：获取 JSONResponse 的 body"""
    import json

    return json.loads(response.body.decode())
