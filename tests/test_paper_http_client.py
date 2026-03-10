"""测试 paper_search/http_client.py 模块"""
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.paper_search.http_client import HTTPClient, HTTPStatusError


# ============================================================================
# HTTPStatusError 测试
# ============================================================================


@pytest.mark.asyncio
class TestHTTPStatusError:
    """HTTPStatusError 异常测试"""

    def test_http_status_error_creation(self) -> None:
        """测试异常创建"""
        error = HTTPStatusError(
            method="GET",
            url="https://example.com",
            status_code=404,
            body="Not Found"
        )
        assert error.method == "GET"
        assert error.url == "https://example.com"
        assert error.status_code == 404
        assert error.body == "Not Found"
        assert error.retry_after is None

    def test_http_status_error_with_retry_after(self) -> None:
        """测试带 retry_after 的异常"""
        error = HTTPStatusError(
            method="POST",
            url="https://example.com",
            status_code=429,
            body="Rate limited",
            retry_after=5.0
        )
        assert error.retry_after == 5.0

    def test_http_status_error_str_message(self) -> None:
        """测试异常字符串消息"""
        error = HTTPStatusError(
            method="GET",
            url="https://example.com/api",
            status_code=500,
            body="Internal Server Error"
        )
        error_str = str(error)
        assert "GET" in error_str
        assert "https://example.com/api" in error_str
        assert "500" in error_str


# ============================================================================
# HTTPClient 测试
# ============================================================================


@pytest.mark.asyncio
class TestHTTPClient:
    """HTTPClient 客户端测试"""

    async def test_client_initialization(self) -> None:
        """测试客户端初始化"""
        client = HTTPClient()
        assert client.timeout == 30.0
        assert client.headers is None

    async def test_client_with_custom_timeout(self) -> None:
        """测试自定义超时"""
        client = HTTPClient(timeout=60.0)
        assert client.timeout == 60.0

    async def test_client_with_custom_headers(self) -> None:
        """测试自定义请求头"""
        headers = {"Authorization": "Bearer token123"}
        client = HTTPClient(headers=headers)
        assert client.headers == headers

    async def test_get_json_success(self) -> None:
        """测试 get_json 成功获取"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {"key": "value"}

        with patch("requests.get", return_value=mock_response) as mock_get:
            client = HTTPClient()
            result = await client.get_json("https://api.example.com/data")

            assert result == {"key": "value"}
            mock_get.assert_called_once()

    async def test_get_json_with_params(self) -> None:
        """测试 get_json 带查询参数"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {"results": []}

        with patch("requests.get", return_value=mock_response) as mock_get:
            client = HTTPClient()
            await client.get_json(
                "https://api.example.com/search",
                params={"q": "test", "limit": "10"}
            )

            call_kwargs = mock_get.call_args.kwargs
            assert call_kwargs["params"] == {"q": "test", "limit": "10"}

    async def test_get_json_with_headers(self) -> None:
        """测试 get_json 带自定义请求头"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {}

        with patch("requests.get", return_value=mock_response) as mock_get:
            client = HTTPClient(headers={"X-Default": "default"})
            await client.get_json(
                "https://api.example.com/data",
                headers={"X-Custom": "custom"}
            )

            call_kwargs = mock_get.call_args.kwargs
            headers = call_kwargs["headers"]
            assert headers["X-Default"] == "default"
            assert headers["X-Custom"] == "custom"

    async def test_get_json_http_error(self) -> None:
        """测试 get_json HTTP 错误"""
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 404
        mock_response.text = "Not Found"

        with patch("requests.get", return_value=mock_response):
            client = HTTPClient()
            with pytest.raises(HTTPStatusError) as exc_info:
                await client.get_json("https://api.example.com/notfound")

            assert exc_info.value.status_code == 404

    async def test_get_text_success(self) -> None:
        """测试 get_text 成功获取"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.encoding = "utf-8"
        mock_response.text = "Sample text content"

        with patch("requests.get", return_value=mock_response):
            client = HTTPClient()
            result = await client.get_text("https://example.com/page")
            assert result == "Sample text content"

    async def test_get_text_with_encoding(self) -> None:
        """测试 get_text 带编码"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.encoding = None
        mock_response.text = "Content"

        with patch("requests.get", return_value=mock_response):
            client = HTTPClient()
            result = await client.get_text("https://example.com")
            assert result == "Content"

    async def test_post_json_success(self) -> None:
        """测试 post_json 成功"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {"success": True}

        with patch("requests.post", return_value=mock_response) as mock_post:
            client = HTTPClient()
            result = await client.post_json(
                "https://api.example.com/create",
                json_body={"name": "test"}
            )

            assert result == {"success": True}
            call_kwargs = mock_post.call_args.kwargs
            assert call_kwargs["json"] == {"name": "test"}

    async def test_post_json_with_headers(self) -> None:
        """测试 post_json 带请求头"""
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {}

        with patch("requests.post", return_value=mock_response) as mock_post:
            client = HTTPClient(headers={"X-Auth": "token"})
            await client.post_json(
                "https://api.example.com/create",
                json_body={},
                headers={"X-Extra": "value"}
            )

            call_kwargs = mock_post.call_args.kwargs
            headers = call_kwargs["headers"]
            assert headers["X-Auth"] == "token"
            assert headers["X-Extra"] == "value"

    async def test_get_status_and_json_success(self) -> None:
        """测试 get_status_and_json 成功"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "value"}

        with patch("requests.get", return_value=mock_response):
            client = HTTPClient()
            status, data = await client.get_status_and_json("https://api.example.com/data")
            assert status == 200
            assert data == {"data": "value"}

    async def test_get_status_and_json_non_json_response(self) -> None:
        """测试 get_status_and_json 非 JSON 响应"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Not JSON")

        with patch("requests.get", return_value=mock_response):
            client = HTTPClient()
            status, data = await client.get_status_and_json("https://api.example.com/data")
            assert status == 200
            assert data is None

    async def test_get_status_and_json_error_status(self) -> None:
        """测试 get_status_and_json 错误状态"""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.json.return_value = None

        with patch("requests.get", return_value=mock_response):
            client = HTTPClient()
            status, data = await client.get_status_and_json("https://api.example.com/notfound")
            assert status == 404
            assert data is None

    @pytest.mark.asyncio
    async def test_download_to_file_success(self, tmp_path: Path) -> None:
        """测试下载到文件成功"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.iter_content.return_value = [b"chunk1", b"chunk2"]
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        mock_get = MagicMock()
        mock_get.return_value.__enter__ = MagicMock(return_value=mock_response)
        mock_get.return_value.__exit__ = MagicMock(return_value=False)

        with patch("requests.get", return_value=mock_get.return_value):
            client = HTTPClient()
            dest = tmp_path / "test.txt"
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest
            )

            assert result is True
            assert dest.exists()
            content = dest.read_bytes()
            assert content == b"chunk1chunk2"

    @pytest.mark.asyncio
    async def test_download_to_file_creates_parent_dirs(self, tmp_path: Path) -> None:
        """测试下载时创建父目录"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.iter_content.return_value = [b"data"]
        mock_response.raise_for_status = MagicMock()

        mock_get = MagicMock()
        mock_get.return_value.__enter__ = MagicMock(return_value=mock_response)
        mock_get.return_value.__exit__ = MagicMock(return_value=False)
        mock_get.return_value.iter_content = mock_response.iter_content
        mock_get.return_value.status_code = 200
        mock_get.return_value.raise_for_status = mock_response.raise_for_status

        with patch("requests.get", return_value=mock_get.return_value):
            client = HTTPClient()
            dest = tmp_path / "subdir" / "nested" / "file.txt"
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest
            )

            assert result is True
            assert dest.exists()

    @pytest.mark.asyncio
    async def test_download_to_file_failure(self, tmp_path: Path) -> None:
        """测试下载失败"""
        mock_get = MagicMock()
        mock_get.return_value.__enter__.side_effect = Exception("Network error")

        with patch("requests.get", return_value=mock_get.return_value):
            client = HTTPClient()
            dest = tmp_path / "test.txt"
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest
            )

            assert result is False

    @pytest.mark.asyncio
    async def test_download_to_file_http_error(self, tmp_path: Path) -> None:
        """测试下载 HTTP 错误"""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = requests.HTTPError("Not Found")

        mock_get = MagicMock()
        mock_get.return_value.__enter__ = MagicMock(return_value=mock_response)
        mock_get.return_value.__exit__ = MagicMock(return_value=False)
        mock_get.return_value.status_code = 404
        mock_get.return_value.raise_for_status = mock_response.raise_for_status

        with patch("requests.get", return_value=mock_get.return_value):
            client = HTTPClient()
            dest = tmp_path / "test.txt"
            result = await client.download_to_file(
                "https://example.com/missing.txt",
                dest_path=dest
            )

            assert result is False

    def test_merged_headers_with_defaults(self) -> None:
        """测试合并默认请求头"""
        client = HTTPClient(headers={"X-Default": "value"})
        merged = client._merged_headers(None)
        assert merged == {"X-Default": "value"}

    def test_merged_headers_with_extra(self) -> None:
        """测试合并额外请求头"""
        client = HTTPClient(headers={"X-Default": "value"})
        merged = client._merged_headers({"X-Extra": "extra"})
        assert merged == {"X-Default": "value", "X-Extra": "extra"}

    def test_merged_headers_no_defaults(self) -> None:
        """测试无默认请求头"""
        client = HTTPClient()
        merged = client._merged_headers({"X-Only": "only"})
        assert merged == {"X-Only": "only"}

    @staticmethod
    def test_retry_after_seconds_with_numeric_value() -> None:
        """测试数字类型 Retry-After"""
        mock_response = MagicMock()
        mock_response.headers = {"Retry-After": "60"}

        result = HTTPClient._retry_after_seconds(mock_response)
        assert result == 60.0

    @staticmethod
    def test_retry_after_seconds_with_negative_value() -> None:
        """测试负数 Retry-After"""
        mock_response = MagicMock()
        mock_response.headers = {"Retry-After": "-5"}

        result = HTTPClient._retry_after_seconds(mock_response)
        assert result == 0.0

    @staticmethod
    def test_retry_after_seconds_with_invalid_string() -> None:
        """测试无效字符串 Retry-After"""
        mock_response = MagicMock()
        mock_response.headers = {"Retry-After": "invalid"}

        result = HTTPClient._retry_after_seconds(mock_response)
        assert result is None

    @staticmethod
    def test_retry_after_seconds_empty_header() -> None:
        """测试空 Retry-After"""
        mock_response = MagicMock()
        mock_response.headers = {}

        result = HTTPClient._retry_after_seconds(mock_response)
        assert result is None

    @staticmethod
    def test_retry_after_seconds_whitespace_header() -> None:
        """测试空格 Retry-After"""
        mock_response = MagicMock()
        mock_response.headers = {"Retry-After": "  "}

        result = HTTPClient._retry_after_seconds(mock_response)
        assert result is None
