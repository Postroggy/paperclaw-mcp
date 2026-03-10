"""测试 src.util 模块的未覆盖路径"""

import base64
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.util import (
    is_pdf_url,
    has_v1_client,
    is_auth_error,
    remove_key_from_global,
    _get_random_headers,
    http_search,
)


class TestIsPdfUrl:
    """测试 is_pdf_url 函数"""

    def test_is_pdf_url_direct(self) -> None:
        """测试直接 PDF URL"""
        assert is_pdf_url("https://example.com/file.pdf") is True

    def test_is_pdf_url_with_trailing_slash(self) -> None:
        """测试带尾部斜杠的 PDF URL"""
        assert is_pdf_url("https://example.com/file.pdf/") is True

    def test_is_pdf_url_with_pdf_in_path(self) -> None:
        """测试路径中包含 .pdf/ 的 URL"""
        assert is_pdf_url("https://example.com/docs.pdf/page1") is True

    def test_is_pdf_url_uppercase(self) -> None:
        """测试大写 PDF 扩展名"""
        assert is_pdf_url("https://example.com/file.PDF") is True

    def test_is_pdf_url_mixed_case(self) -> None:
        """测试混合大小写 PDF 扩展名"""
        assert is_pdf_url("https://example.com/file.Pdf") is True

    def test_is_pdf_url_not_pdf(self) -> None:
        """测试非 PDF URL"""
        assert is_pdf_url("https://example.com/page.html") is False

    def test_is_pdf_url_with_query_params(self) -> None:
        """测试带查询参数的 PDF URL - 实际实现不支持"""
        # is_pdf_url 只检查 endswith 和 ".pdf/" 的包含关系
        # file.pdf?download=1 不以 .pdf 结尾，所以返回 False
        assert is_pdf_url("https://example.com/file.pdf?download=1") is False

    def test_is_pdf_url_with_fragment(self) -> None:
        """测试带片段的 PDF URL - 实际实现不支持"""
        # file.pdf#page=5 不以 .pdf 结尾，所以返回 False
        assert is_pdf_url("https://example.com/file.pdf#page=5") is False


class TestHasV1Client:
    """测试 has_v1_client 函数"""

    def test_has_v1_client_with_v1(self) -> None:
        """测试支持 v1 的客户端"""
        mock_client = MagicMock()
        mock_client.v1 = MagicMock()
        assert has_v1_client(mock_client) is True

    def test_has_v1_client_without_v1(self) -> None:
        """测试不支持 v1 的客户端"""
        mock_client = MagicMock(spec=["scrape"])
        assert has_v1_client(mock_client) is False

    def test_has_v1_client_with_v1_none(self) -> None:
        """测试 v1 属性为 None 的情况"""
        mock_client = MagicMock()
        mock_client.v1 = None
        assert has_v1_client(mock_client) is False


class TestIsAuthError:
    """测试 is_auth_error 函数"""

    def test_is_auth_error_with_unauthorized(self) -> None:
        """测试包含 unauthorized 的错误"""
        assert is_auth_error("Unauthorized access") is True

    def test_is_auth_error_with_401(self) -> None:
        """测试包含 401 的错误"""
        assert is_auth_error("Error 401: Unauthorized") is True

    def test_is_auth_error_with_invalid_key(self) -> None:
        """测试包含 invalid key 的错误"""
        # 使用包含 "invalid key" 子串的字符串
        assert is_auth_error("invalid key provided") is True
        assert is_auth_error("Invalid Key") is True

    def test_is_auth_error_with_authentication_failed(self) -> None:
        """测试包含 authentication failed 的错误"""
        assert is_auth_error("Authentication failed") is True

    def test_is_auth_error_with_forbidden(self) -> None:
        """测试包含 forbidden 的错误"""
        assert is_auth_error("Forbidden") is True

    def test_is_auth_error_with_403(self) -> None:
        """测试包含 403 的错误"""
        assert is_auth_error("Error 403: Forbidden") is True

    def test_is_auth_error_case_insensitive(self) -> None:
        """测试大小写不敏感"""
        assert is_auth_error("UNAUTHORIZED") is True
        assert is_auth_error("Unauthorized") is True
        assert is_auth_error("unauthorized") is True

    def test_is_auth_error_with_non_auth_error(self) -> None:
        """测试非认证错误"""
        assert is_auth_error("Network timeout") is False
        assert is_auth_error("Rate limit exceeded") is False

    def test_is_auth_error_with_empty_string(self) -> None:
        """测试空字符串"""
        assert is_auth_error("") is False

    def test_is_auth_error_with_none(self) -> None:
        """测试 None"""
        assert is_auth_error(None) is False


class TestRemoveKeyFromGlobal:
    """测试 remove_key_from_global 函数"""

    def test_remove_key_from_global_existing_key(self) -> None:
        """测试移除存在的密钥"""
        # 设置测试密钥
        test_key = "test-key-123"
        original_keys = ["key1", "key2", test_key, "key3"]

        import src.util
        src.util.FIRECRAWL_API_KEYS = original_keys.copy()

        result = remove_key_from_global(test_key)
        assert result is True
        assert test_key not in src.util.FIRECRAWL_API_KEYS
        assert len(src.util.FIRECRAWL_API_KEYS) == 3

    def test_remove_key_from_global_non_existing_key(self) -> None:
        """测试移除不存在的密钥"""
        import src.util
        src.util.FIRECRAWL_API_KEYS = ["key1", "key2", "key3"]

        result = remove_key_from_global("non-existent")
        assert result is False
        assert len(src.util.FIRECRAWL_API_KEYS) == 3

    def test_remove_key_from_global_empty_list(self) -> None:
        """测试从空列表移除"""
        import src.util
        src.util.FIRECRAWL_API_KEYS = []

        result = remove_key_from_global("any-key")
        assert result is False

    def test_remove_key_from_global_duplicate_keys(self) -> None:
        """测试移除重复密钥"""
        import src.util
        src.util.FIRECRAWL_API_KEYS = ["key1", "dup", "key2", "dup", "key3"]

        result = remove_key_from_global("dup")
        assert result is True
        assert "dup" not in src.util.FIRECRAWL_API_KEYS
        assert len(src.util.FIRECRAWL_API_KEYS) == 3


class TestGetRandomHeaders:
    """测试 _get_random_headers 函数"""

    def test_get_random_headers_structure(self) -> None:
        """测试返回的请求头结构"""
        headers = _get_random_headers()
        assert isinstance(headers, dict)
        assert "User-Agent" in headers
        assert "Accept" in headers
        assert "Accept-Language" in headers
        assert "Accept-Encoding" in headers

    def test_get_random_headers_user_agent(self) -> None:
        """测试 User-Agent 在有效池中"""
        from src.util import _USER_AGENTS
        headers = _get_random_headers()
        assert headers["User-Agent"] in _USER_AGENTS

    def test_get_random_headers_randomness(self) -> None:
        """测试随机性（多次调用可能不同）"""
        headers_list = [_get_random_headers()["User-Agent"] for _ in range(100)]
        # 应该至少有几种不同的 User-Agent
        assert len(set(headers_list)) > 1

    def test_get_random_headers_specific_fields(self) -> None:
        """测试特定字段的值"""
        headers = _get_random_headers()
        assert headers["DNT"] == "1"
        assert headers["Connection"] == "keep-alive"
        assert headers["Upgrade-Insecure-Requests"] == "1"


class TestHttpSearch:
    """测试 http_search 函数"""

    @pytest.mark.asyncio
    async def test_http_search_get_method(self) -> None:
        """测试 GET 方法"""
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value={"status": "ok"})
        # getattr 应该返回方法，然后调用它
        mock_client.getattr = lambda name: getattr(mock_client, name)

        result = await http_search(mock_client, "get", "https://example.com")
        assert result == {"status": "ok"}
        mock_client.get.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_http_search_post_method(self) -> None:
        """测试 POST 方法"""
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(return_value={"status": "created"})
        mock_client.getattr = lambda name: getattr(mock_client, name)

        result = await http_search(mock_client, "post", "https://example.com", json={"key": "value"})
        assert result == {"status": "created"}
        mock_client.post.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_http_search_with_params(self) -> None:
        """测试带参数的请求"""
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value={"status": "ok"})
        mock_client.getattr = lambda name: getattr(mock_client, name)

        await http_search(mock_client, "get", "https://example.com", params={"q": "test"})
        mock_client.get.assert_awaited_with("https://example.com", params={"q": "test"}, json=None)


class TestConvertSerperToSerpapiEdgeCases:
    """测试 convert_serper_to_serpapi 的边界情况"""

    def test_convert_with_none_year(self) -> None:
        """测试 year 为 None 的情况"""
        from src.util import convert_serper_to_serpapi

        data = [
            {
                "title": "Test Paper",
                "link": "https://example.com/paper",
                "snippet": "A test paper",
                "year": None,
            }
        ]
        result = convert_serper_to_serpapi(data)
        assert len(result) == 1
        assert result[0]["title"] == "Test Paper"

    def test_convert_with_minimal_data(self) -> None:
        """测试最小数据"""
        from src.util import convert_serper_to_serpapi

        data = [{"title": "Test"}]
        result = convert_serper_to_serpapi(data)
        assert len(result) == 1
        assert result[0]["title"] == "Test"
        assert result[0]["link"] is None
        assert result[0]["snippet"] is None

    def test_convert_publication_info_parsing_complex(self) -> None:
        """测试复杂的 publicationInfo 解析"""
        from src.util import convert_serper_to_serpapi

        data = [
            {
                "title": "Test",
                "publicationInfo": "Author One, Author Two, Author Three - Journal Name 2023"
            }
        ]
        result = convert_serper_to_serpapi(data)
        authors = result[0]["publication_info"]["authors"]
        assert len(authors) == 3
        assert authors[0]["name"] == "Author One"
        assert authors[1]["name"] == "Author Two"
        assert authors[2]["name"] == "Author Three"

    def test_convert_with_empty_publication_info(self) -> None:
        """测试空的 publicationInfo"""
        from src.util import convert_serper_to_serpapi

        data = [{"title": "Test", "publicationInfo": ""}]
        result = convert_serper_to_serpapi(data)
        assert result[0]["publication_info"]["summary"] == "N/A"
        assert result[0]["publication_info"]["authors"] == []

    def test_convert_with_ellipsis_in_authors(self) -> None:
        """测试作者名包含省略号"""
        from src.util import convert_serper_to_serpapi

        data = [
            {
                "title": "Test",
                "publicationInfo": "Author One, Author Two, et al… - Journal"
            }
        ]
        result = convert_serper_to_serpapi(data)
        # 应该移除省略号
        assert "…" not in result[0]["publication_info"]["authors"][0]["name"]

    def test_convert_position_enumeration(self) -> None:
        """测试位置枚举从 1 开始"""
        from src.util import convert_serper_to_serpapi

        data = [
            {"title": "First"},
            {"title": "Second"},
            {"title": "Third"},
        ]
        result = convert_serper_to_serpapi(data)
        assert result[0]["position"] == 1
        assert result[1]["position"] == 2
        assert result[2]["position"] == 3

    def test_convert_with_unicode_in_pdf_url(self) -> None:
        """测试 PDF URL 包含 Unicode 字符"""
        from src.util import convert_serper_to_serpapi

        data = [
            {
                "title": "Test",
                "pdfUrl": "https://example.com/论文.pdf"
            }
        ]
        result = convert_serper_to_serpapi(data)
        # 应该有 resources 字段
        assert "resources" in result[0]
        assert result[0]["resources"][0]["file_format"] == "PDF"
