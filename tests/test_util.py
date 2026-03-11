"""测试 src/util.py 中的工具函数"""
import base64
import binascii
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx
import src.util

from src.util import (
    is_base64,
    convert_serper_to_serpapi,
    download_pdf,
    serpapi_search_util,
    serper_search_util,
)


# ============================================================================
# is_base64 tests
# ============================================================================


class TestIsBase64:
    """测试 is_base64 函数"""

    def test_valid_base64_string(self) -> None:
        """测试有效的 Base64 字符串"""
        valid_b64 = base64.b64encode(b"test content").decode()
        assert is_base64(valid_b64) is True

    def test_valid_base64_with_padding(self) -> None:
        """测试带填充的有效 Base64"""
        assert is_base64("dGVzdA==") is True
        assert is_base64("dGVzdDEyMw==") is True

    def test_valid_base64_without_padding(self) -> None:
        """测试不带填充的有效 Base64 (长度必须是4的倍数)"""
        # "dGVzdA" 长度为5，不是4的倍数，应该返回 False
        assert is_base64("dGVzdA") is False
        # 正确的不带填充的 Base64 (长度为4的倍数)
        # "SGVsbG8h" 是 "Hello!" 的 base64 编码 (8字符，4的倍数)
        assert is_base64("SGVsbG8h") is True

    def test_invalid_base64_string(self) -> None:
        """测试无效的 Base64 字符串"""
        assert is_base64("not@base64!") is False
        assert is_base64("test string") is False

    def test_empty_string(self) -> None:
        """测试空字符串"""
        assert is_base64("") is False

    def test_invalid_length(self) -> None:
        """测试无效长度 (不是 4 的倍数)"""
        assert is_base64("abcde") is False

    def test_url_safe_base64_valid(self) -> None:
        """测试 URL 安全的 Base64"""
        # URL-safe Base64 uses - and _ instead of + and /
        url_safe = base64.urlsafe_b64encode(b"test content").decode()
        assert is_base64(url_safe, url_safe=True) is True

    def test_url_safe_base64_with_conversion(self) -> None:
        """测试 URL 安全 Base64 转换"""
        # "abc-defg_xyz" 转换后为 "abc+defg/xyz" (12字符，4的倍数)
        # 这是有效的 Base64 字符串
        url_safe_b64 = "abc-defg_xyz"
        result = is_base64(url_safe_b64, url_safe=True)
        assert result is True

        # 测试包含无效字符的 URL-safe Base64
        invalid_url_safe = "abc@defg_xyz"  # @ 不是有效字符
        result = is_base64(invalid_url_safe, url_safe=True)
        assert result is False


class TestIsBase64DecodeError:
    """is_base64 边界情况测试以覆盖 70-71 行"""

    def test_is_base64_decode_error(self) -> None:
        """测试解码失败（非验证错误）"""
        # A string that passes regex but fails b64decode with validate=True
        # This will hit the exception handler at lines 70-71
        invalid_b64 = "abcd==="  # Valid length and chars, but invalid base64
        assert not is_base64(invalid_b64)


# ============================================================================
# convert_serper_to_serpapi tests
# ============================================================================


class TestConvertSerperToSerpapi:
    """测试 convert_serper_to_serpapi 函数"""

    def test_convert_empty_list(self) -> None:
        """测试空列表转换"""
        result = convert_serper_to_serpapi([])
        assert result == []

    def test_convert_single_item(self) -> None:
        """测试单项转换"""
        serper_data = [
            {
                "title": "Test Paper",
                "link": "https://example.com/paper",
                "snippet": "Test abstract",
                "id": "test_id",
                "year": "2024",
                "citedBy": 10,
                "publicationInfo": "Author A - Journal 2024",
                "pdfUrl": "https://example.com/paper.pdf",
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        assert len(result) == 1
        assert result[0]["position"] == 1
        assert result[0]["title"] == "Test Paper"
        assert result[0]["link"] == "https://example.com/paper"
        assert result[0]["snippet"] == "Test abstract"
        assert result[0]["result_id"] == "test_id"

    def test_convert_multiple_items(self) -> None:
        """测试多项转换"""
        serper_data = [
            {
                "title": f"Paper {i}",
                "link": f"https://example.com/paper{i}",
                "snippet": f"Abstract {i}",
            }
            for i in range(1, 4)
        ]

        result = convert_serper_to_serpapi(serper_data)

        assert len(result) == 3
        assert result[0]["position"] == 1
        assert result[1]["position"] == 2
        assert result[2]["position"] == 3

    def test_convert_with_minimal_fields(self) -> None:
        """测试只有必需字段的转换"""
        serper_data = [{"title": "Test", "link": "https://example.com"}]

        result = convert_serper_to_serpapi(serper_data)

        assert len(result) == 1
        assert result[0]["title"] == "Test"
        assert result[0]["link"] == "https://example.com"

    def test_convert_with_pdf_link(self) -> None:
        """测试包含 PDF 链接的转换"""
        serper_data = [
            {
                "title": "Test",
                "link": "https://example.com/paper",
                "pdfUrl": "https://example.com/paper.pdf",
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        assert "resources" in result[0]
        assert len(result[0]["resources"]) == 1
        assert result[0]["resources"][0]["link"] == "https://example.com/paper.pdf"

    def test_convert_publication_info_parsing(self) -> None:
        """测试出版信息解析"""
        serper_data = [
            {
                "title": "Test",
                "link": "https://example.com",
                "publicationInfo": "John Doe, Jane Smith - Nature 2024",
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        assert "publication_info" in result[0]
        assert result[0]["publication_info"]["summary"] == "John Doe, Jane Smith - Nature 2024"
        assert len(result[0]["publication_info"]["authors"]) > 0

    def test_convert_without_pdf_link(self) -> None:
        """测试没有 PDF 链接的转换"""
        serper_data = [{"title": "Test", "link": "https://example.com"}]

        result = convert_serper_to_serpapi(serper_data)

        # 没有 resources 字段
        assert "resources" not in result[0]

    def test_convert_with_malformed_pdf_link(self) -> None:
        """测试格式错误的 PDF 链接（触发异常处理）"""
        serper_data = [
            {
                "title": "Test",
                "link": "https://example.com",
                "pdfUrl": "not a valid url!!!",  # 无效 URL，但仍会被添加为资源
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        # 即使 URL 格式错误，由于 pdf_link 有值，resources 会被添加
        # 异常只在提取 domain 时被捕获，link 仍会被添加
        assert "resources" in result[0]
        # domain 提取失败，所以 title 为空字符串或原始域名提取失败
        # 链接仍然被添加
        assert result[0]["resources"][0]["link"] == "not a valid url!!!"

    def test_convert_with_empty_pdf_link(self) -> None:
        """测试空 PDF 链接"""
        serper_data = [
            {
                "title": "Test",
                "link": "https://example.com",
                "pdfUrl": "",
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        # 空 URL 不会添加到 resources
        assert "resources" not in result[0] or len(result[0].get("resources", [])) == 0


class TestConvertSerperInvalidUrl:
    """convert_serper_to_serpapi 边界情况测试以覆盖 191-192 行"""

    def test_convert_with_invalid_pdf_url(self) -> None:
        """测试 PDF URL 解析失败时的异常处理"""
        serper_data = [
            {
                "title": "Test",
                "link": "https://example.com",
                # Invalid URL that causes urlparse to fail
                "pdfUrl": "://invalid-url-without-protocol",
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        # Resources are still added because pdf_link is truthy,
        # but domain extraction fails (empty title)
        assert len(result) == 1
        assert "resources" in result[0]
        assert result[0]["resources"][0]["link"] == "://invalid-url-without-protocol"
        assert result[0]["resources"][0]["title"] == ""  # Domain extraction failed


# ============================================================================
# download_pdf tests
# ============================================================================


@pytest.mark.asyncio
class TestDownloadPDF:
    """测试 download_pdf 函数"""

    async def test_download_valid_pdf(self) -> None:
        """测试下载有效的 PDF"""
        pdf_content = b"%PDF-1.4\n%test pdf content"
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"Content-Type": "application/pdf"}
        mock_response.content = pdf_content

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.head.return_value = (
                mock_response
            )
            mock_client.return_value.__aenter__.return_value.get.return_value = (
                mock_response
            )

            result = await download_pdf("https://example.com/file.pdf")

            expected = base64.b64encode(pdf_content).decode()
            assert result == expected

    async def test_download_non_pdf_content_type(self) -> None:
        """测试下载非 PDF 内容类型"""
        mock_head_response = MagicMock()
        mock_head_response.status_code = 200
        mock_head_response.headers = {"Content-Type": "text/html"}

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.head.return_value = (
                mock_head_response
            )

            result = await download_pdf("https://example.com/page.html")

            assert result == ""

    async def test_download_timeout(self) -> None:
        """测试下载超时"""
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.head.side_effect = (
                httpx.TimeoutException("Timeout")
            )

            result = await download_pdf("https://example.com/file.pdf")

            assert result == ""

    async def test_download_http_error(self) -> None:
        """测试 HTTP 错误"""
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.head.side_effect = (
                httpx.HTTPStatusError("Not found", request=MagicMock(), response=mock_response)
            )

            result = await download_pdf("https://example.com/file.pdf")

            assert result == ""


@pytest.mark.asyncio
class TestDownloadPdfEdgeCases:
    """download_pdf 边界情况测试以覆盖 248, 253, 255 行"""

    async def test_download_get_non_pdf_content_type(self) -> None:
        """测试 GET 请求返回非 PDF 内容类型"""
        mock_head_response = MagicMock()
        mock_head_response.status_code = 200
        mock_head_response.headers = {"Content-Type": "text/html"}

        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.headers = {"Content-Type": "text/html"}
        mock_get_response.content = b"<html></html>"

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(return_value=mock_head_response)
            mock_client.get = AsyncMock(return_value=mock_get_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.html")

            assert result == ""

    async def test_download_timeout_exception(self) -> None:
        """测试超时异常处理"""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(side_effect=httpx.TimeoutException("Timeout"))
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.pdf")

            assert result == ""

    async def test_download_http_status_error(self) -> None:
        """测试 HEAD HTTP 状态错误异常处理（被内层捕获继续到 GET）"""
        mock_head_response = MagicMock()
        mock_head_response.status_code = 404
        mock_head_response.headers = {}

        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.headers = {"Content-Type": "application/pdf"}
        mock_get_response.content = b"%PDF-test"

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            # HEAD raises HTTPStatusError but inner try-except catches it and continues to GET
            mock_head_error = httpx.HTTPStatusError(
                "Not found", request=MagicMock(), response=mock_head_response
            )
            mock_client.head = AsyncMock(side_effect=mock_head_error)
            mock_client.get = AsyncMock(return_value=mock_get_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.pdf")

            # GET succeeds and returns PDF content
            assert result == base64.b64encode(b"%PDF-test").decode()

    async def test_download_get_timeout(self) -> None:
        """测试 GET 请求超时（覆盖 253 行）"""
        from src.util import download_pdf

        mock_head_response = MagicMock()
        mock_head_response.status_code = 200
        mock_head_response.headers = {"Content-Type": "application/pdf"}

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(return_value=mock_head_response)
            # GET raises TimeoutException - this goes to outer exception handler at line 252-253
            mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("GET timeout"))
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.pdf")

        assert result == ""

    async def test_download_get_http_status_error(self) -> None:
        """测试 GET 请求 HTTP 状态错误（覆盖 255 行）"""
        from src.util import download_pdf

        mock_head_response = MagicMock()
        mock_head_response.status_code = 200
        mock_head_response.headers = {"Content-Type": "application/pdf"}

        mock_get_response = MagicMock()
        mock_get_response.status_code = 404
        # get_resp.raise_for_status will be called, need to make it raise HTTPStatusError

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(return_value=mock_head_response)

            # Create an async function that raises HTTPStatusError when called
            async def raise_http_status_error(*args, **kwargs):
                raise httpx.HTTPStatusError(
                    "Not found", request=MagicMock(), response=mock_get_response
                )

            mock_client.get = raise_http_status_error
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.pdf")

        assert result == ""


# ============================================================================
# serpapi_search_util tests
# ============================================================================


@pytest.mark.asyncio
class TestSerpapiSearchUtil:
    """测试 serpapi_search_util 函数"""

    async def test_successful_search(self, monkeypatch) -> None:
        """测试成功的搜索"""
        # 设置 API key
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        # 创建 mock response - json() 是异步方法
        async def mock_json_func():
            return {"organic_results": [{"title": "Result 1", "link": "https://example.com/1"}]}

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = mock_json_func

        # Mock httpx.AsyncClient context manager - 使用与 serper 相同的模式
        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serpapi_search_util(query="test", engine="google")
            assert len(result) == 1
            assert result[0]["title"] == "Result 1"

    async def test_search_with_error_response(self, monkeypatch) -> None:
        """测试错误响应"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            with pytest.raises(Exception):
                await serpapi_search_util(query="test", engine="google")

    async def test_search_with_rate_limit(self, monkeypatch) -> None:
        """测试速率限制 (429)"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Your account has run out of searches"

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            with pytest.raises(Exception):
                await serpapi_search_util(query="test", engine="google")


# ============================================================================
# serper_search_util tests
# ============================================================================


@pytest.mark.asyncio
class TestSerperSearchUtil:
    """测试 serper_search_util 函数"""

    async def test_successful_search(self) -> None:
        """测试成功的搜索"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "organic": [
                {
                    "title": "Result 1",
                    "link": "https://example.com/1",
                    "snippet": "Snippet 1",
                }
            ]
        }

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serper_search_util(query="test", engine="google")

            assert len(result) == 1
            assert result[0]["title"] == "Result 1"

    async def test_search_with_different_engines(self) -> None:
        """测试不同的搜索引擎"""
        engines = ["google", "google_scholar", "google_patents"]

        for engine in engines:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"organic": []}

            with patch("httpx.AsyncClient") as mock_client_class:
                mock_client = MagicMock()
                mock_client.get = AsyncMock(return_value=mock_response)
                mock_client_class.return_value.__aenter__.return_value = mock_client

                result = await serper_search_util(query="test", engine=engine)
                assert isinstance(result, list)

    async def test_search_with_error(self) -> None:
        """测试错误响应 - 返回空列表而不是抛出异常"""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Error"

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            # serper_search_util 在错误时返回空列表而不是抛出异常
            result = await serper_search_util(query="test", engine="google")
            assert result == []


@pytest.mark.asyncio
class TestSerperSearchUtilEdgeCases:
    """serper_search_util 边界情况测试以覆盖 332-333 行"""

    async def test_serper_unknown_engine_fallback(self) -> None:
        """测试未知引擎使用后备方案"""
        from src.util import serper_search_util, Config

        with patch.object(Config, "SERPER_SERVER", "http://test"):
            with patch("src.util.SERPER_API_KEYS", ["test-key"]):
                mock_response = MagicMock()
                mock_response.status_code = 200
                mock_response.json.return_value = {"organic": []}

                with patch("httpx.AsyncClient") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client.get = AsyncMock(return_value=mock_response)
                    mock_client_class.return_value.__aenter__.return_value = mock_client

                    # Test with unknown engine that has underscore
                    result = await serper_search_util("test", "unknown_engine")

                    # Should use the fallback: engine.split("_")[-1] = "engine"
                    assert isinstance(result, list)


# ============================================================================
# Other utility functions tests
# ============================================================================


class TestGetResultsPerPage:
    """测试 _get_results_per_page 函数"""

    def test_get_results_per_page_google(self) -> None:
        """测试 Google 引擎的每页结果数"""
        from src.util import _get_results_per_page

        result = _get_results_per_page("google")
        assert result == 10

    def test_get_results_per_page_google_light(self) -> None:
        """测试 Google Light 引擎的每页结果数"""
        from src.util import _get_results_per_page

        result = _get_results_per_page("google_light")
        assert result == 10

    def test_get_results_per_page_google_scholar(self) -> None:
        """测试 Google Scholar 引擎的每页结果数"""
        from src.util import _get_results_per_page

        result = _get_results_per_page("google_scholar")
        assert result == 10

    def test_get_results_per_page_google_patents(self) -> None:
        """测试 Google Patents 引擎的每页结果数"""
        from src.util import _get_results_per_page

        result = _get_results_per_page("google_patents")
        assert result == 10

    def test_get_results_per_page_unknown_engine(self) -> None:
        """测试未知引擎的每页结果数"""
        from src.util import _get_results_per_page

        result = _get_results_per_page("unknown_engine")
        assert result == 10


class TestGetPaginationParams:
    """测试 _get_pagination_params 函数"""

    def test_get_pagination_params_google(self) -> None:
        """测试 Google 引擎的分页参数"""
        from src.util import _get_pagination_params

        result = _get_pagination_params("google", page=1, results_per_page=10)
        assert result == {"start": 0}

        result = _get_pagination_params("google", page=2, results_per_page=10)
        assert result == {"start": 10}

        result = _get_pagination_params("google", page=3, results_per_page=10)
        assert result == {"start": 20}

    def test_get_pagination_params_google_light(self) -> None:
        """测试 Google Light 引擎的分页参数"""
        from src.util import _get_pagination_params

        result = _get_pagination_params("google_light", page=1, results_per_page=10)
        assert result == {"start": 0}

        result = _get_pagination_params("google_light", page=5, results_per_page=10)
        assert result == {"start": 40}

    def test_get_pagination_params_google_scholar(self) -> None:
        """测试 Google Scholar 引擎的分页参数（使用 start + num）"""
        from src.util import _get_pagination_params

        result = _get_pagination_params("google_scholar", page=1, results_per_page=10)
        assert result == {"start": 0, "num": 10}

        result = _get_pagination_params("google_scholar", page=2, results_per_page=10)
        assert result == {"start": 10, "num": 10}

        result = _get_pagination_params("google_scholar", page=3, results_per_page=20)
        assert result == {"start": 40, "num": 20}

    def test_get_pagination_params_google_patents(self) -> None:
        """测试 Google Patents 引擎的分页参数（使用 page + num）"""
        from src.util import _get_pagination_params

        result = _get_pagination_params("google_patents", page=1, results_per_page=10)
        assert result == {"page": 1, "num": 10}

        result = _get_pagination_params("google_patents", page=3, results_per_page=20)
        assert result == {"page": 3, "num": 20}

    def test_get_pagination_params_unknown_engine(self) -> None:
        """测试未知引擎的分页参数（默认使用 start）"""
        from src.util import _get_pagination_params

        result = _get_pagination_params("unknown", page=2, results_per_page=10)
        assert result == {"start": 10}


@pytest.mark.asyncio
class TestSerpapiSearchUtilPagination:
    """测试 serpapi_search_util 的分页功能"""

    async def test_search_with_page_param(self, monkeypatch) -> None:
        """测试带 page 参数的搜索"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        async def mock_json_func():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(1, 11)]}

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = mock_json_func

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serpapi_search_util(query="test", engine="google", page=2)

            # 验证请求参数包含正确的 start 值
            call_args = mock_client.get.call_args
            params = call_args[1]["params"]
            assert params["start"] == 10  # page=2 -> start=10
            assert len(result) == 10

    async def test_search_with_limit_no_pagination_needed(self, monkeypatch) -> None:
        """测试 limit 不超过单页限制时的搜索"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        async def mock_json_func():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(1, 6)]}

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = mock_json_func

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serpapi_search_util(query="test", engine="google", limit=5)

            # 只调用一次
            assert mock_client.get.call_count == 1
            assert len(result) == 5

    async def test_search_with_limit_multi_page(self, monkeypatch) -> None:
        """测试 limit 超过单页限制时的多页搜索"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        async def mock_json1():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(1, 11)]}

        async def mock_json2():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(11, 16)]}

        page1_response = MagicMock()
        page1_response.status_code = 200
        page1_response.json = mock_json1

        page2_response = MagicMock()
        page2_response.status_code = 200
        page2_response.json = mock_json2

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(side_effect=[page1_response, page2_response])
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serpapi_search_util(query="test", engine="google", limit=15)

            # 应该调用两次
            assert mock_client.get.call_count == 2
            # 第一次调用 start=0
            call1_params = mock_client.get.call_args_list[0][1]["params"]
            assert call1_params["start"] == 0
            # 第二次调用 start=10
            call2_params = mock_client.get.call_args_list[1][1]["params"]
            assert call2_params["start"] == 10
            # 返回 15 条结果
            assert len(result) == 15

    async def test_search_with_limit_exact_page_boundary(self, monkeypatch) -> None:
        """测试 limit 恰好等于一页结果数"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        async def mock_json_func():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(1, 11)]}

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = mock_json_func

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serpapi_search_util(query="test", engine="google", limit=10)

            # 只调用一次
            assert mock_client.get.call_count == 1
            assert len(result) == 10

    async def test_search_with_page_and_limit_combination(self, monkeypatch) -> None:
        """测试 page 和 limit 组合使用"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        async def mock_json1():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(11, 21)]}

        async def mock_json2():
            return {"organic_results": [{"title": f"Result {i}", "link": f"https://example.com/{i}"} for i in range(21, 26)]}

        page1_response = MagicMock()
        page1_response.status_code = 200
        page1_response.json = mock_json1

        page2_response = MagicMock()
        page2_response.status_code = 200
        page2_response.json = mock_json2

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(side_effect=[page1_response, page2_response])
            mock_client_class.return_value.__aenter__.return_value = mock_client

            # 从第 2 页开始获取 15 条结果
            result = await serpapi_search_util(query="test", engine="google", page=2, limit=15)

            # 第一次调用 start=10 (page=2)
            call1_params = mock_client.get.call_args_list[0][1]["params"]
            assert call1_params["start"] == 10
            # 第二次调用 start=20 (page=3)
            call2_params = mock_client.get.call_args_list[1][1]["params"]
            assert call2_params["start"] == 20
            # 返回 15 条结果
            assert len(result) == 15

    async def test_search_with_limit_none_uses_default(self, monkeypatch) -> None:
        """测试 limit=None 时使用默认值"""
        monkeypatch.setattr(src.util, "SERPAPI_API_KEYS", ["test-key"])

        async def mock_json_func():
            return {"organic_results": [{"title": "Result 1", "link": "https://example.com/1"}]}

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json = mock_json_func

        with patch("src.util.httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serpapi_search_util(query="test", engine="google", limit=None)

            # limit=None 只获取一页
            assert mock_client.get.call_count == 1
            call_params = mock_client.get.call_args[1]["params"]
            assert "num" not in call_params  # Google 不使用 num


@pytest.mark.asyncio
class TestSerperSearchUtilPagination:
    """测试 serper_search_util 的分页功能"""

    async def test_search_with_page_param(self) -> None:
        """测试带 page 参数的搜索"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "organic": [{"title": "Result 1", "link": "https://example.com/1", "snippet": "Snippet 1"}]
        }

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serper_search_util(query="test", engine="google", page=2)

            # 验证请求参数包含正确的 page 值
            call_args = mock_client.get.call_args
            params = call_args[1]["params"]
            assert params["page"] == 2
            assert len(result) == 1

    async def test_search_with_limit_multi_page(self) -> None:
        """测试 limit 超过单页限制时的多页搜索（Serper 每页固定10条）"""
        page1_response = MagicMock()
        page1_response.status_code = 200
        page1_response.json.return_value = {
            "organic": [{"title": f"Result {i}", "link": f"https://example.com/{i}", "snippet": f"Snippet {i}"} for i in range(1, 11)]
        }

        page2_response = MagicMock()
        page2_response.status_code = 200
        page2_response.json.return_value = {
            "organic": [{"title": f"Result {i}", "link": f"https://example.com/{i}", "snippet": f"Snippet {i}"} for i in range(11, 16)]
        }

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(side_effect=[page1_response, page2_response])
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await serper_search_util(query="test", engine="google", limit=15)

            # 应该调用两次
            assert mock_client.get.call_count == 2
            # 第一次调用 page=1
            call1_params = mock_client.get.call_args_list[0][1]["params"]
            assert call1_params["page"] == 1
            # 第二次调用 page=2
            call2_params = mock_client.get.call_args_list[1][1]["params"]
            assert call2_params["page"] == 2
            # 返回 15 条结果
            assert len(result) == 15


class TestEngineMaps:
    """测试 ENGINE_MAPS 配置"""

    def test_engine_maps_structure(self) -> None:
        """测试引擎映射结构"""
        from src.util import ENGINE_MAPS

        assert isinstance(ENGINE_MAPS, dict)
        assert "google" in ENGINE_MAPS
        assert "google_light" in ENGINE_MAPS
        assert "google_scholar" in ENGINE_MAPS
        assert "google_patents" in ENGINE_MAPS

    def test_engine_maps_values(self) -> None:
        """测试引擎映射值"""
        from src.util import ENGINE_MAPS

        assert ENGINE_MAPS["google"] == "search"
        assert ENGINE_MAPS["google_light"] == "search"
        assert ENGINE_MAPS["google_scholar"] == "scholar"
        assert ENGINE_MAPS["google_patents"] == "patents"


class TestIsPdfUrl:
    """is_pdf_url 函数额外测试"""

    def test_is_pdf_url_basic(self) -> None:
        """测试基本 PDF URL"""
        from src.util import is_pdf_url
        assert is_pdf_url("http://example.com/file.pdf")
        assert is_pdf_url("https://example.com/file.pdf")

    def test_is_pdf_url_with_trailing_slash(self) -> None:
        """测试带尾部斜杠的 PDF URL"""
        from src.util import is_pdf_url
        assert is_pdf_url("http://example.com/file.pdf/")

    def test_is_pdf_url_with_pdf_in_path(self) -> None:
        """测试路径中包含 .pdf/ 的情况"""
        from src.util import is_pdf_url
        assert is_pdf_url("http://example.com/files/document.pdf/download")

    def test_is_pdf_url_case_insensitive(self) -> None:
        """测试大小写不敏感"""
        from src.util import is_pdf_url
        assert is_pdf_url("http://example.com/file.PDF")

    def test_is_pdf_url_negative(self) -> None:
        """测试非 PDF URL"""
        from src.util import is_pdf_url
        assert not is_pdf_url("http://example.com/file.html")
        assert not is_pdf_url("http://example.com/file")


class TestIsAuthError:
    """is_auth_error 函数测试"""

    def test_is_auth_error_unauthorized(self) -> None:
        """测试 unauthorized 关键字"""
        from src.util import is_auth_error
        assert is_auth_error("Unauthorized access")

    def test_is_auth_error_401(self) -> None:
        """测试 401"""
        from src.util import is_auth_error
        assert is_auth_error("Error 401")

    def test_is_auth_error_invalid_key(self) -> None:
        """测试 invalid key"""
        from src.util import is_auth_error
        assert is_auth_error("Invalid key")
        assert is_auth_error("invalid key provided")

    def test_is_auth_error_authentication_failed(self) -> None:
        """测试 authentication failed"""
        from src.util import is_auth_error
        assert is_auth_error("Authentication failed")

    def test_is_auth_error_forbidden(self) -> None:
        """测试 forbidden"""
        from src.util import is_auth_error
        assert is_auth_error("Forbidden")

    def test_is_auth_error_403(self) -> None:
        """测试 403"""
        from src.util import is_auth_error
        assert is_auth_error("Error 403")

    def test_is_auth_error_negative(self) -> None:
        """测试非认证错误"""
        from src.util import is_auth_error
        assert not is_auth_error("Network error")
        assert not is_auth_error("")


class TestHasV1Client:
    """has_v1_client 函数测试"""

    def test_has_v1_client_with_v1(self) -> None:
        """测试有 v1 属性"""
        from src.util import has_v1_client
        mock_client = MagicMock()
        mock_client.v1 = MagicMock()
        assert has_v1_client(mock_client)

    def test_has_v1_client_without_v1(self) -> None:
        """测试无 v1 属性"""
        from src.util import has_v1_client
        mock_client = MagicMock(spec=[])  # Empty spec means no attributes
        assert not has_v1_client(mock_client)

    def test_has_v1_client_attribute_error(self) -> None:
        """测试属性访问抛出异常"""
        from src.util import has_v1_client

        class ClientWithPropertyError:
            @property
            def v1(self):
                raise AttributeError("v1 not available")

        mock_client = ClientWithPropertyError()
        assert not has_v1_client(mock_client)


class TestGetRandomHeaders:
    """_get_random_headers 函数测试"""

    def test_get_random_headers_structure(self) -> None:
        """测试请求头结构"""
        from src.util import _get_random_headers
        headers = _get_random_headers()

        assert "User-Agent" in headers
        assert "Accept" in headers
        assert "Accept-Language" in headers
        assert "Accept-Encoding" in headers
        assert "DNT" in headers
        assert "Connection" in headers

    def test_get_random_headers_values(self) -> None:
        """测试请求头值"""
        from src.util import _get_random_headers
        headers = _get_random_headers()

        assert isinstance(headers["User-Agent"], str)
        assert len(headers["User-Agent"]) > 0
        assert headers["DNT"] == "1"


class TestFireCrawlConfig:
    """FireCrawlConfig 数据类测试"""

    def test_firecrawl_config_creation(self) -> None:
        """测试创建配置"""
        from src.util import FireCrawlConfig
        config = FireCrawlConfig(
            api_keys=["key1", "key2"],
            api_url="http://test",
            timeout=30,
        )
        assert config.api_keys == ["key1", "key2"]
        assert config.api_url == "http://test"
        assert config.timeout == 30


class TestRemoveKeyFromGlobal:
    """remove_key_from_global 函数测试"""

    @patch("src.util.FIRECRAWL_API_KEYS", ["key1", "key2", "key3"])
    def test_remove_key_from_global_success(self) -> None:
        """测试成功移除 key - 函数当前被禁用，总是返回 False"""
        from src.util import remove_key_from_global
        result = remove_key_from_global("key2")
        # 函数当前被禁用，总是返回 False
        assert result is False

    @patch("src.util.FIRECRAWL_API_KEYS", ["key1", "key2", "key3"])
    def test_remove_key_from_global_not_found(self) -> None:
        """测试 key 不存在"""
        from src.util import remove_key_from_global
        result = remove_key_from_global("key4")
        assert result is False


@pytest.mark.asyncio
class TestHttpSearchErrorHandling:
    """测试 http_search 函数错误处理"""

    async def test_http_search_with_nonexistent_method(self) -> None:
        """测试调用不存在的方法"""
        from src.util import http_search

        mock_client = MagicMock()
        mock_client.getattr = MagicMock(side_effect=AttributeError("Method not found"))

        with pytest.raises(AttributeError):
            await http_search(mock_client, "nonexistent", "https://example.com")

    async def test_http_search_propagates_exceptions(self) -> None:
        """测试异常传播"""
        from src.util import http_search

        mock_client = MagicMock()
        mock_client.get = AsyncMock(side_effect=ValueError("Test error"))
        mock_client.getattr = lambda name: getattr(mock_client, name)

        with pytest.raises(ValueError, match="Test error"):
            await http_search(mock_client, "get", "https://example.com")


# ============================================================================
# search_server tests
# ============================================================================


@pytest.mark.asyncio
class TestSearchServer:
    """search_server 函数测试以覆盖 281, 285-286 行"""

    async def test_search_server_serpapi(self) -> None:
        """测试 SERPAPI 搜索"""
        from src.util import search_server, Config

        with patch.object(Config, "SEARCH_ENABLE", "SERPAPI"):
            with patch.object(Config, "SERPAPI_SERVER", "http://test"):
                with patch.object(Config, "SERPAPI_API_KEY", "test-key"):
                    with patch("src.util.serpapi_search_util", return_value=[]):
                        result = await search_server("test query", "google")
                        assert result == []

    async def test_search_server_serper(self) -> None:
        """测试 SERPER 搜索"""
        from src.util import search_server, Config

        with patch.object(Config, "SEARCH_ENABLE", "SERPER"):
            with patch.object(Config, "SERPER_SERVER", "http://test"):
                with patch.object(Config, "SERPER_API_KEY", "test-key"):
                    with patch("src.util.serper_search_util", return_value=[]):
                        result = await search_server("test query", "google")
                        assert result == []

    async def test_search_server_unknown_provider(self) -> None:
        """测试未知的搜索提供商"""
        from src.util import search_server, Config, logger

        with patch.object(Config, "SEARCH_ENABLE", "UNKNOWN"):
            with patch("src.util.logger") as mock_logger:
                result = await search_server("test query", "google")
                assert result == {}
                # Verify error was logged
                mock_logger.error.assert_called_once()


# ============================================================================
# firecrawl_scrape_util tests
# ============================================================================


@pytest.mark.asyncio
class TestFirecrawlScrapeUtil:
    """firecrawl_scrape_util 函数测试"""

    async def test_firecrawl_no_server_configured(self) -> None:
        """测试没有配置服务器时抛出异常"""
        from fastapi import HTTPException
        from src.util import firecrawl_scrape_util, Config

        # Clear cache to avoid interference
        firecrawl_scrape_util.cache_clear()

        with patch.object(Config, "FIRECRAWL_SERVER", None):
            with patch.object(Config, "SELF_FIRECRAWL_SERVER", None):
                with patch("src.util.FIRECRAWL_API_KEYS", []):
                    with patch("src.util.download_pdf", return_value=""):
                        with pytest.raises(HTTPException) as exc_info:
                            await firecrawl_scrape_util("http://example.com")
                        # FireCrawlError status_code 是 502
                        assert exc_info.value.status_code == 502

    async def test_firecrawl_pdf_download_success(self) -> None:
        """测试 PDF 直接下载成功（覆盖 378-382 行）"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                with patch("src.util.download_pdf", return_value="base64pdfcontent"):
                    with patch("src.util.is_pdf_url", return_value=True):
                        with patch("src.util.is_base64", return_value=True):
                            with patch("src.util.AsyncFirecrawl", side_effect=Exception("Should not be called")):
                                result = await firecrawl_scrape_util("http://example.com/file.pdf", parse_pdf=False)

        assert result.type == "pdf"
        assert result.content == "base64pdfcontent"

    async def test_firecrawl_pdf_download_fails_uses_firecrawl(self) -> None:
        """测试 PDF 下载失败后使用 Firecrawl（覆盖 383 行）"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        # Create mock result that will return markdown (not base64)
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.markdown = "# Markdown content"
        mock_result.error = None

        async def mock_scrape(*args, **kwargs):
            return mock_result

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape
        mock_instance.v1 = None  # No v1 client available

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):  # Also patch Config attr
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=True):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    result = await firecrawl_scrape_util("http://example.com/file.pdf", parse_pdf=False)

        # "# Markdown content" is not valid base64 (17 chars, not multiple of 4)
        assert result.type == "markdown"
        assert result.content == "# Markdown content"

    async def test_firecrawl_only_local_server_configured(self) -> None:
        """测试只配置本地服务器"""
        from src.util import firecrawl_scrape_util
        from src.config import Config

        firecrawl_scrape_util.cache_clear()

        mock_result = MagicMock()
        mock_result.success = True
        mock_result.markdown = "Local content"
        mock_result.error = None

        async def mock_scrape(*args, **kwargs):
            return mock_result

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape

        # Patch Config at the source module level
        with patch("src.config.Config.FIRECRAWL_SERVER", None):
            with patch("src.config.Config.SELF_FIRECRAWL_SERVER", "http://local"):
                with patch("src.config.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                    with patch("src.config.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=False):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    result = await firecrawl_scrape_util("http://example.com")

        assert result.content == "Local content"

    async def test_firecrawl_auth_error_removes_key(self) -> None:
        """测试认证错误时移除 key - 功能已禁用"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        async def mock_scrape(*args, **kwargs):
            raise Exception("Unauthorized - 401 invalid key")

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape

        # Track that remove_key_from_global was called
        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=False):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    with patch("src.util.remove_key_from_global") as mock_remove:
                                        # Should try and fail, raising an exception
                                        # Note: remove_key_from_global call is disabled in code
                                        with pytest.raises(Exception):
                                            await firecrawl_scrape_util("http://example.com")
                                        # Verify key removal was NOT called (feature disabled)
                                        mock_remove.assert_not_called()

    async def test_firecrawl_all_keys_fail(self) -> None:
        """测试所有 key 都失败"""
        from fastapi import HTTPException
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        async def mock_scrape(*args, **kwargs):
            raise Exception("Server error")

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["key1", "key2"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "key1,key2"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=False):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    # 现在代码抛出 FireCrawlError(HTTPException子类)而不是普通Exception
                                    with pytest.raises(HTTPException) as exc_info:
                                        await firecrawl_scrape_util("http://example.com")
                                    # FireCrawlError 的 status_code 是 502
                                    assert exc_info.value.status_code == 502

    async def test_firecrawl_v1_api_for_pdf(self) -> None:
        """测试使用 v1 API 获取 PDF（覆盖 427-438 行）"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        # Mock v1 client
        mock_v1_result = MagicMock()
        mock_v1_result.success = True
        mock_v1_result.markdown = "# v1 content"  # Not base64
        mock_v1_result.error = None

        async def mock_v1_scrape(*args, **kwargs):
            return mock_v1_result

        mock_v1 = MagicMock()
        mock_v1.scrape_url = mock_v1_scrape

        mock_instance = MagicMock()
        mock_instance.v1 = mock_v1

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=True):
                                with patch("src.util.has_v1_client", return_value=True):
                                    with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                        result = await firecrawl_scrape_util("http://example.com/file.pdf", parse_pdf=False)

        # "# v1 content" is not valid base64
        assert result.type == "markdown"
        assert result.content == "# v1 content"

    async def test_firecrawl_v2_with_pdf_parser(self) -> None:
        """测试 v2 API 使用 PDF 解析器"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        mock_result = MagicMock()
        mock_result.success = True
        mock_result.markdown = "# Parsed content"
        mock_result.error = None

        async def mock_scrape(*args, **kwargs):
            return mock_result

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=True):
                                with patch("src.util.has_v1_client", return_value=False):
                                    with patch("firecrawl.v2.types.PDFParser"):
                                        with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                            result = await firecrawl_scrape_util("http://example.com/file.pdf", parse_pdf=True)

        assert result.content == "# Parsed content"

    async def test_firecrawl_pdf_content_type_detection(self) -> None:
        """测试 PDF 内容类型检测"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        # Create valid base64 content
        base64_content = base64.b64encode(b"PDF content").decode()
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.markdown = base64_content
        mock_result.error = None

        async def mock_scrape(*args, **kwargs):
            return mock_result

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=False):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    result = await firecrawl_scrape_util("http://example.com")

        # base64_content is valid base64, so type should be "pdf"
        assert result.type == "pdf"
        assert result.content == base64_content


# ============================================================================
# stable_search and realtime_search tests
# ============================================================================


@pytest.mark.asyncio
class TestStableAndRealtimeSearch:
    """测试缓存搜索包装函数"""

    async def test_stable_search(self) -> None:
        """测试 stable_search 函数"""
        from src.util import stable_search, search_server

        with patch("src.util.search_server", return_value={"results": "test"}):
            result = await stable_search("test query", "google")

        assert result == {"results": "test"}

    async def test_realtime_search(self) -> None:
        """测试 realtime_search 函数"""
        from src.util import realtime_search, search_server

        with patch("src.util.search_server", return_value={"results": "test"}):
            result = await realtime_search("test query", "google")

        assert result == {"results": "test"}


# ============================================================================
# Additional firecrawl exception handling tests
# ============================================================================


@pytest.mark.asyncio
class TestFirecrawlExceptionHandling:
    """firecrawl_scrape_util 异常处理测试"""

    async def test_firecrawl_exception_during_scrape_auth_error(self) -> None:
        """测试 scrape 调用抛出认证错误异常（覆盖 485-495 行）"""
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        mock_result = MagicMock()
        mock_result.success = False
        mock_result.error = "Authentication failed"

        async def mock_scrape_auth_error(*args, **kwargs):
            raise Exception("Unauthorized")

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape_auth_error
        mock_instance.v1 = None

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=False):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    with patch("src.util.remove_key_from_global") as mock_remove:
                                        with pytest.raises(Exception):
                                            await firecrawl_scrape_util("http://example.com")

                                        # Key removal feature is disabled, should not be called
                                        mock_remove.assert_not_called()

    async def test_firecrawl_exception_during_scrape_non_auth(self) -> None:
        """测试 scrape 调用抛出非认证错误异常（覆盖 485, 497-499 行）"""
        from fastapi import HTTPException
        from src.util import firecrawl_scrape_util, Config

        firecrawl_scrape_util.cache_clear()

        async def mock_scrape_timeout(*args, **kwargs):
            raise Exception("Network timeout")

        mock_instance = MagicMock()
        mock_instance.scrape = mock_scrape_timeout
        mock_instance.v1 = None

        with patch.object(Config, "FIRECRAWL_SERVER", "http://test"):
            with patch.object(Config, "FIRECRAWL_TIMEOUT", 30):
                with patch("src.util.FIRECRAWL_API_KEYS", ["test-key"]):
                    with patch("src.util.Config.FIRECRAWL_API_KEY", "test-key"):
                        with patch("src.util.download_pdf", return_value=""):
                            with patch("src.util.is_pdf_url", return_value=False):
                                with patch("src.util.AsyncFirecrawl", return_value=mock_instance):
                                    # 现在代码抛出 FireCrawlError(HTTPException子类)而不是普通Exception
                                    with pytest.raises(HTTPException) as exc_info:
                                        await firecrawl_scrape_util("http://example.com")
                                    # FireCrawlError 的 status_code 是 502
                                    assert exc_info.value.status_code == 502


# ============================================================================
# Edge case tests for remaining uncovered lines
# ============================================================================


class TestConvertSerperUrlParseException:
    """测试 convert_serper_to_serpapi urlparse 异常处理（191-192 行）"""

    def test_convert_with_invalid_pdf_url_type(self) -> None:
        """测试 pdfUrl 为非字符串类型时触发 urlparse 异常（覆盖 191-192 行）"""
        # Pass an integer which is truthy but causes urlparse to fail
        serper_data = [
            {
                "title": "Test",
                "link": "https://example.com",
                "snippet": "Test snippet",
                "pdfUrl": 12345,  # Integer instead of string
            }
        ]

        result = convert_serper_to_serpapi(serper_data)

        # Should complete successfully, just skip the invalid pdfUrl
        assert len(result) == 1
        assert result[0]["title"] == "Test"
        # resources should not be added due to urlparse error
        assert "resources" not in result[0] or len(result[0].get("resources", [])) == 0


@pytest.mark.asyncio
class TestDownloadPdfMoreEdgeCases:
    """download_pdf 边界情况测试以覆盖 248, 253, 255 行"""

    async def test_download_get_returns_html_then_pdf(self) -> None:
        """测试 HEAD 失败但 GET 返回非 PDF（覆盖 248 行）"""
        from src.util import download_pdf

        # HEAD fails with RequestError to trigger GET request
        import httpx

        mock_head_error = httpx.RequestError("HEAD request failed")

        # GET returns HTML (non-PDF) content-type
        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.headers = {"Content-Type": "text/html; charset=utf-8"}
        mock_get_response.content = b"<html>Some content</html>"
        mock_get_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(side_effect=mock_head_error)
            mock_client.get = AsyncMock(return_value=mock_get_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file")

        # GET returns non-PDF content-type, should return empty string
        assert result == ""

    async def test_download_get_empty_content(self) -> None:
        """测试 GET 请求返回空内容时的处理"""
        from src.util import download_pdf

        mock_head_response = MagicMock()
        mock_head_response.status_code = 200
        mock_head_response.headers = {"Content-Type": "application/pdf"}

        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.headers = {"Content-Type": "application/pdf"}
        mock_get_response.content = b""

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(return_value=mock_head_response)
            mock_client.get = AsyncMock(return_value=mock_get_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.pdf")

        # Empty PDF content should return empty string
        assert result == ""

    async def test_download_head_200_get_404(self) -> None:
        """测试 HEAD 200 但 GET 404（覆盖 255 行 HTTPStatusError）"""
        from src.util import download_pdf

        mock_head_response = MagicMock()
        mock_head_response.status_code = 200
        mock_head_response.headers = {"Content-Type": "application/pdf"}

        mock_get_response = MagicMock()
        mock_get_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = MagicMock()
            mock_client.head = AsyncMock(return_value=mock_head_response)
            mock_client.get = AsyncMock(return_value=mock_get_response)
            mock_client_class.return_value.__aenter__.return_value = mock_client

            result = await download_pdf("http://example.com/file.pdf")

        assert result == ""


class TestIsBase64ExceptionEdgeCase:
    """is_base64 异常边界情况测试以覆盖 70-71 行"""

    def test_is_base64_with_decode_error(self) -> None:
        """测试 b64decode 抛出意外异常（覆盖 70-71 行）"""
        import base64

        # Since no valid base64 string will fail validation after passing regex,
        # we need to mock b64decode to raise an unexpected exception
        valid_b64 = "AAAA"  # Passes all checks

        with patch("src.util.base64.b64decode", side_effect=ValueError("Unexpected error")):
            result = is_base64(valid_b64)

        # Should return False due to exception in except block
        assert result is False
