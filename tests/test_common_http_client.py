"""测试 src/common/http_client.py 模块"""
import asyncio
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from email.utils import formatdate

import pytest
import requests

from src.common.http_client import HTTPClient, HTTPStatusError


# ============================================================================
# HTTPStatusError Tests
# ============================================================================


class TestHTTPStatusError:
    """HTTPStatusError 异常测试"""

    def test_http_status_error_creation(self) -> None:
        """测试异常创建"""
        error = HTTPStatusError(
            method="GET",
            url="https://example.com",
            status_code=404,
            body="Not Found",
        )
        assert error.method == "GET"
        assert error.url == "https://example.com"
        assert error.status_code == 404
        assert error.body == "Not Found"
        assert error.retry_after is None
        assert "GET https://example.com -> HTTP 404" in str(error)

    def test_http_status_error_with_retry_after(self) -> None:
        """测试带 retry_after 的异常"""
        error = HTTPStatusError(
            method="POST",
            url="https://example.com",
            status_code=429,
            body="Rate Limited",
            retry_after=5.0,
        )
        assert error.retry_after == 5.0

    def test_http_status_error_long_body_truncated(self) -> None:
        """测试长 body 被截断"""
        long_body = "x" * 600
        error = HTTPStatusError(
            method="GET",
            url="https://example.com",
            status_code=500,
            body=long_body,
        )
        assert len(error.body) == 600
        assert len(str(error)) < 700  # Message should truncate body


# ============================================================================
# HTTPClient Initialization Tests
# ============================================================================


class TestHTTPClientInit:
    """HTTPClient 初始化测试"""

    def test_http_client_init_default(self) -> None:
        """测试默认初始化"""
        client = HTTPClient()
        assert client.timeout == 30.0
        assert client.headers is None

    def test_http_client_init_with_timeout(self) -> None:
        """测试自定义 timeout"""
        client = HTTPClient(timeout=60.0)
        assert client.timeout == 60.0

    def test_http_client_init_with_headers(self) -> None:
        """测试自定义 headers"""
        headers = {"User-Agent": "TestAgent", "Authorization": "Bearer token"}
        client = HTTPClient(headers=headers)
        assert client.headers == headers


# ============================================================================
# HTTPClient._merged_headers Tests
# ============================================================================


class TestHTTPClientMergedHeaders:
    """_merged_headers 方法测试"""

    def test_merged_headers_no_defaults(self) -> None:
        """测试无默认 headers"""
        client = HTTPClient()
        result = client._merged_headers({"X-Custom": "value"})
        assert result == {"X-Custom": "value"}

    def test_merged_headers_with_defaults(self) -> None:
        """测试有默认 headers"""
        client = HTTPClient(headers={"User-Agent": "DefaultAgent"})
        result = client._merged_headers({"X-Custom": "value"})
        assert result == {"User-Agent": "DefaultAgent", "X-Custom": "value"}

    def test_merged_headers_override(self) -> None:
        """测试覆盖默认 headers"""
        client = HTTPClient(headers={"User-Agent": "DefaultAgent"})
        result = client._merged_headers({"User-Agent": "CustomAgent"})
        assert result == {"User-Agent": "CustomAgent"}

    def test_merged_headers_none_extra(self) -> None:
        """测试 extra 为 None"""
        client = HTTPClient(headers={"User-Agent": "DefaultAgent"})
        result = client._merged_headers(None)
        assert result == {"User-Agent": "DefaultAgent"}

    def test_merged_headers_both_none(self) -> None:
        """测试都为 None"""
        client = HTTPClient()
        result = client._merged_headers(None)
        assert result == {}


# ============================================================================
# HTTPClient._retry_after_seconds Tests
# ============================================================================


class TestHTTPClientRetryAfter:
    """_retry_after_seconds 方法测试"""

    def test_retry_after_no_header(self) -> None:
        """测试无 Retry-After header"""
        resp = MagicMock()
        resp.headers = {}
        result = HTTPClient._retry_after_seconds(resp)
        assert result is None

    def test_retry_after_empty_header(self) -> None:
        """测试空 Retry-After header"""
        resp = MagicMock()
        resp.headers.get.return_value = ""
        result = HTTPClient._retry_after_seconds(resp)
        assert result is None

    def test_retry_after_numeric(self) -> None:
        """测试数字格式的 Retry-After"""
        resp = MagicMock()
        resp.headers.get.return_value = "60"
        result = HTTPClient._retry_after_seconds(resp)
        assert result == 60.0

    def test_retry_after_float_string(self) -> None:
        """测试浮点数字符串格式的 Retry-After"""
        resp = MagicMock()
        resp.headers.get.return_value = "30.5"
        result = HTTPClient._retry_after_seconds(resp)
        assert result == 30.5

    def test_retry_after_negative_clamped(self) -> None:
        """测试负值被限制为 0"""
        resp = MagicMock()
        resp.headers.get.return_value = "-10"
        result = HTTPClient._retry_after_seconds(resp)
        assert result == 0.0

    @patch("src.common.http_client.parsedate_to_datetime")
    def test_retry_after_http_date(self, mock_parse_dt: MagicMock) -> None:
        """测试 HTTP-date 格式的 Retry-After"""
        future_time = datetime.now(timezone.utc) + timedelta(seconds=120)
        mock_parse_dt.return_value = future_time

        resp = MagicMock()
        # Use RFC 2822 date format - formatdate takes a timestamp as positional arg
        resp.headers.get.return_value = formatdate(future_time.timestamp())

        result = HTTPClient._retry_after_seconds(resp)
        assert result is not None
        assert result >= 0.0
        assert result <= 150  # Should be around 120 seconds

    def test_retry_after_invalid_format(self) -> None:
        """测试无效格式返回 None"""
        resp = MagicMock()
        resp.headers.get.return_value = "invalid-date"
        # Mock parsedate_to_datetime to raise exception
        with patch("src.common.http_client.parsedate_to_datetime", side_effect=ValueError):
            result = HTTPClient._retry_after_seconds(resp)
            assert result is None


# ============================================================================
# HTTPClient.get_json Tests
# ============================================================================


@pytest.mark.asyncio
class TestHTTPClientGetJson:
    """get_json 方法测试"""

    async def test_get_json_success(self) -> None:
        """测试成功获取 JSON"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {"key": "value"}
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response) as mock_get:
            result = await client.get_json("https://example.com/api")
            assert result == {"key": "value"}
            mock_get.assert_called_once()

    async def test_get_json_with_params(self) -> None:
        """测试带参数的请求"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = []
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response) as mock_get:
            result = await client.get_json(
                "https://example.com/api", params={"q": "test"}
            )
            assert result == []
            mock_get.assert_called_once()
            call_kwargs = mock_get.call_args.kwargs
            assert call_kwargs["params"] == {"q": "test"}

    async def test_get_json_with_headers(self) -> None:
        """测试带自定义 headers"""
        client = HTTPClient(headers={"User-Agent": "DefaultAgent"})
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {}
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response) as mock_get:
            await client.get_json(
                "https://example.com/api", headers={"Authorization": "Bearer token"}
            )
            call_kwargs = mock_get.call_args.kwargs
            expected_headers = {
                "User-Agent": "DefaultAgent",
                "Authorization": "Bearer token",
            }
            assert call_kwargs["headers"] == expected_headers

    async def test_get_json_404_error(self) -> None:
        """测试 404 错误"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            with pytest.raises(HTTPStatusError) as exc_info:
                await client.get_json("https://example.com/notfound")
            assert exc_info.value.status_code == 404
            assert exc_info.value.method == "GET"

    async def test_get_json_500_error_with_retry_after(self) -> None:
        """测试 500 错误带 Retry-After"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_response.headers = {"Retry-After": "30"}

        with patch("requests.get", return_value=mock_response):
            with pytest.raises(HTTPStatusError) as exc_info:
                await client.get_json("https://example.com/api")
            assert exc_info.value.retry_after == 30.0


# ============================================================================
# HTTPClient.get_text Tests
# ============================================================================


@pytest.mark.asyncio
class TestHTTPClientGetText:
    """get_text 方法测试"""

    async def test_get_text_success(self) -> None:
        """测试成功获取文本"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.text = "Plain text response"
        mock_response.encoding = "utf-8"
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            result = await client.get_text("https://example.com/text")
            assert result == "Plain text response"

    async def test_get_text_with_encoding(self) -> None:
        """测试处理编码"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.text = "编码测试"
        mock_response.encoding = None
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            result = await client.get_text("https://example.com/text")
            # Should default to utf-8 when encoding is None
            assert result == "编码测试"

    async def test_get_text_error(self) -> None:
        """测试错误情况"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 403
        mock_response.text = "Forbidden"
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            with pytest.raises(HTTPStatusError) as exc_info:
                await client.get_text("https://example.com/text")
            assert exc_info.value.status_code == 403


# ============================================================================
# HTTPClient.post_json Tests
# ============================================================================


@pytest.mark.asyncio
class TestHTTPClientPostJson:
    """post_json 方法测试"""

    async def test_post_json_success(self) -> None:
        """测试成功 POST JSON"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {"success": True}
        mock_response.headers = {}

        with patch("requests.post", return_value=mock_response) as mock_post:
            result = await client.post_json(
                "https://example.com/api",
                json_body={"key": "value"},
            )
            assert result == {"success": True}
            mock_post.assert_called_once()
            call_kwargs = mock_post.call_args.kwargs
            assert call_kwargs["json"] == {"key": "value"}

    async def test_post_json_with_headers(self) -> None:
        """测试带 headers 的 POST"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = True
        mock_response.json.return_value = {}
        mock_response.headers = {}

        with patch("requests.post", return_value=mock_response) as mock_post:
            await client.post_json(
                "https://example.com/api",
                json_body={},
                headers={"Content-Type": "application/json"},
            )
            call_kwargs = mock_post.call_args.kwargs
            assert "Content-Type" in call_kwargs["headers"]

    async def test_post_json_error(self) -> None:
        """测试 POST 错误"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.ok = False
        mock_response.status_code = 400
        mock_response.text = "Bad Request"
        mock_response.headers = {}

        with patch("requests.post", return_value=mock_response):
            with pytest.raises(HTTPStatusError) as exc_info:
                await client.post_json(
                    "https://example.com/api",
                    json_body={"invalid": "data"},
                )
            assert exc_info.value.status_code == 400
            assert exc_info.value.method == "POST"


# ============================================================================
# HTTPClient.get_status_and_json Tests
# ============================================================================


@pytest.mark.asyncio
class TestHTTPClientGetStatusAndJson:
    """get_status_and_json 方法测试"""

    async def test_get_status_and_json_success(self) -> None:
        """测试成功获取状态和 JSON"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "value"}
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            status, data = await client.get_status_and_json("https://example.com/api")
            assert status == 200
            assert data == {"data": "value"}

    async def test_get_status_and_json_invalid_json(self) -> None:
        """测试无效 JSON 返回 None"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            status, data = await client.get_status_and_json("https://example.com/api")
            assert status == 200
            assert data is None

    async def test_get_status_and_json_404(self) -> None:
        """测试 404 状态"""
        client = HTTPClient()
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.json.return_value = None
        mock_response.headers = {}

        with patch("requests.get", return_value=mock_response):
            status, data = await client.get_status_and_json("https://example.com/api")
            assert status == 404
            assert data is None


# ============================================================================
# HTTPClient.download_to_file Tests
# ============================================================================


@pytest.mark.asyncio
class TestHTTPClientDownloadToFile:
    """download_to_file 方法测试"""

    async def test_download_to_file_success(self, tmp_path: Path) -> None:
        """测试成功下载文件"""
        client = HTTPClient()
        dest_path = tmp_path / "test_file.txt"

        # Mock streaming response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}
        mock_response.raise_for_status = MagicMock()

        # Mock iter_content to return chunks
        def mock_iter_content(chunk_size: int):
            return [b"Hello ", b"World", b"!"]

        mock_response.iter_content = mock_iter_content
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch("requests.get", return_value=mock_response):
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest_path,
            )
            assert result is True
            assert dest_path.exists()
            assert dest_path.read_text() == "Hello World!"

    async def test_download_to_file_creates_parent_dir(self, tmp_path: Path) -> None:
        """测试创建父目录"""
        client = HTTPClient()
        dest_path = tmp_path / "subdir" / "nested" / "file.txt"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}
        mock_response.raise_for_status = MagicMock()
        mock_response.iter_content = lambda chunk_size: [b"test"]
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch("requests.get", return_value=mock_response):
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest_path,
            )
            assert result is True
            assert dest_path.exists()

    async def test_download_to_file_http_error(self, tmp_path: Path) -> None:
        """测试 HTTP 错误"""
        client = HTTPClient()
        dest_path = tmp_path / "file.txt"

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(side_effect=requests.HTTPError("404"))
        # Set up as context manager
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch("requests.get", return_value=mock_response):
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest_path,
            )
            assert result is False
            assert not dest_path.exists()

    async def test_download_to_file_cleans_up_partial(
        self, tmp_path: Path
    ) -> None:
        """测试清理不完整的下载"""
        client = HTTPClient()
        dest_path = tmp_path / "file.txt"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {}
        mock_response.raise_for_status = MagicMock(side_effect=Exception("Network error"))
        mock_response.iter_content = MagicMock(return_value=[b"data"])
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)

        with patch("requests.get", return_value=mock_response):
            result = await client.download_to_file(
                "https://example.com/file.txt",
                dest_path=dest_path,
            )
            assert result is False
            # Partial file should be cleaned up
            assert not (tmp_path / "file.txt.part").exists()
