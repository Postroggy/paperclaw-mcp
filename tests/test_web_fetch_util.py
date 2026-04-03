"""测试 src/util.py 中的 web_fetch_util 函数"""
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
import src.util

from src.error_codes import ErrorCode
from src.exceptions import V2APIError


@pytest.mark.asyncio
class TestWebFetchUtilSuccess:
    """web_fetch_util 成功场景测试"""

    async def test_successful_scrape(self) -> None:
        """测试成功爬取网页"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {
                "metadata": {
                    "sourceURL": "https://example.com",
                    "title": "Example Page",
                },
                "markdown": "# Hello World",
                "summary": "A sample page",
            },
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(url="https://example.com")

        assert result.code == 0
        assert result.msg == "ok"
        assert result.data["url"] == "https://example.com"
        assert result.data["title"] == "Example Page"
        assert result.data["markdown"] == "# Hello World"
        assert result.data["summary"] == "A sample page"

    async def test_successful_scrape_with_cloud(self) -> None:
        """测试使用 CLOUD 优先级成功爬取"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {
                "metadata": {
                    "sourceURL": "https://cloud.example.com",
                    "title": "Cloud Page",
                },
                "markdown": "Cloud content",
                "summary": "",
            },
        }

        with patch("src.util.Config.FIRECRAWL_SERVER", "http://cloud"):
            with patch("src.util.FIRECRAWL_API_KEYS", ["cloud-key"]):
                with patch("src.util.Config.FIRECRAWL_PRIORITY", "CLOUD"):
                    with patch("src.util.Config.SELF_FIRECRAWL_SERVER", ""):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(url="https://cloud.example.com")

        assert result.code == 0
        assert result.data["url"] == "https://cloud.example.com"

    async def test_scrape_missing_metadata_uses_url_fallback(self) -> None:
        """测试 metadata 缺失时使用传入的 url"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {
                "markdown": "content",
                "summary": "summary text",
            },
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(url="https://fallback.com")

        assert result.data["url"] == "https://fallback.com"
        assert result.data["title"] == ""

    async def test_pdf_url_adds_pdf_parser(self) -> None:
        """测试 PDF URL 添加 parsers 参数"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {
                "metadata": {"sourceURL": "https://example.com/file.pdf", "title": "PDF"},
                "markdown": "PDF content",
                "summary": "",
            },
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(url="https://example.com/file.pdf")

                            # 验证 payload 包含 parsers
                            call_args = mock_client.post.call_args
                            payload = call_args[1]["json"]
                            assert "parsers" in payload
                            assert payload["parsers"] == ["pdf"]

        assert result.code == 0


@pytest.mark.asyncio
class TestWebFetchUtilConfigError:
    """web_fetch_util 配置错误测试"""

    async def test_no_firecrawl_config(self) -> None:
        """测试没有任何 FireCrawl 配置时抛出异常"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", ""):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", ""):
                with patch("src.util.Config.FIRECRAWL_SERVER", ""):
                    with patch("src.util.FIRECRAWL_API_KEYS", []):
                        with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF,CLOUD"):
                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com")

                            assert exc_info.value.code == ErrorCode.FIRECRAWL_CONFIG_ERROR

    async def test_self_no_api_key_skipped(self) -> None:
        """测试 SELF 有 server 但无 api_key 时跳过"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", ""):
                with patch("src.util.Config.FIRECRAWL_SERVER", ""):
                    with patch("src.util.FIRECRAWL_API_KEYS", []):
                        with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                            with pytest.raises(V2APIError):
                                await web_fetch_util(url="https://example.com")


@pytest.mark.asyncio
class TestWebFetchUtilHttpErrors:
    """web_fetch_util HTTP 错误测试"""

    async def test_404_error(self) -> None:
        """测试 404 错误返回 '地址异常'"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_resp = MagicMock()
        mock_resp.status_code = 404

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError("Not Found", request=MagicMock(), response=mock_resp)
        )

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com/notfound")

                            assert exc_info.value.msg == "地址异常"

    async def test_413_error(self) -> None:
        """测试 413 错误返回 '文件大小超限制'"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_resp = MagicMock()
        mock_resp.status_code = 413

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError("Too Large", request=MagicMock(), response=mock_resp)
        )

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com/large")

                            assert exc_info.value.msg == "文件大小超限制"

    async def test_500_error(self) -> None:
        """测试 500 错误使用默认 custom_msg"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_resp = MagicMock()
        mock_resp.status_code = 500

        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError("Server Error", request=MagicMock(), response=mock_resp)
        )

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com")

                            assert exc_info.value.msg == "服务异常"

    async def test_connect_error(self) -> None:
        """测试连接错误"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(
                                side_effect=httpx.ConnectError("Connection refused")
                            )
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com")

                            assert exc_info.value.msg == "地址异常"

    async def test_timeout_error(self) -> None:
        """测试超时错误"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(
                                side_effect=httpx.TimeoutException("Timeout")
                            )
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com")

                            assert exc_info.value.msg == "服务超时"

    async def test_api_success_false_raises_v2apierror(self) -> None:
        """测试 API 返回 success=False 时抛出 V2APIError"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": False,
            "error": "Page not accessible",
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com")

                            assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR
                            assert exc_info.value.msg == "Page not accessible"

    async def test_generic_exception_continues(self) -> None:
        """测试通用异常继续尝试下一个 key"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "key1"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            # 只有一个 key，抛出通用异常后循环结束
                            mock_client.post = AsyncMock(side_effect=RuntimeError("Unknown"))
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            with pytest.raises(V2APIError) as exc_info:
                                await web_fetch_util(url="https://example.com")

                            assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR


@pytest.mark.asyncio
class TestWebFetchUtilFormats:
    """web_fetch_util formats 参数解析测试"""

    async def test_formats_single(self) -> None:
        """测试单个 format"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {"metadata": {"sourceURL": "https://example.com", "title": ""}, "markdown": "content", "summary": ""},
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(
                                url="https://example.com", formats="html"
                            )

                            payload = mock_client.post.call_args[1]["json"]
                            assert payload["formats"] == ["html"]

    async def test_formats_empty_string_uses_default(self) -> None:
        """测试 formats 为空字符串时使用默认值"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {"metadata": {"sourceURL": "https://example.com", "title": ""}, "markdown": "", "summary": ""},
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(
                                url="https://example.com", formats="   ,,  "
                            )

                            payload = mock_client.post.call_args[1]["json"]
                            assert payload["formats"] == ["markdown", "summary"]

    async def test_formats_multiple_with_spaces(self) -> None:
        """测试多个 format 带空格"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {"metadata": {"sourceURL": "https://example.com", "title": ""}, "markdown": "", "summary": ""},
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(
                                url="https://example.com",
                                formats=" markdown , summary , html ",
                            )

                            payload = mock_client.post.call_args[1]["json"]
                            assert payload["formats"] == ["markdown", "summary", "html"]


@pytest.mark.asyncio
class TestWebFetchUtilPriority:
    """web_fetch_util 优先级和 fallback 测试"""

    async def test_priority_cloud_first(self) -> None:
        """测试 CLOUD 优先时先尝试 CLOUD"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {"metadata": {"sourceURL": "https://example.com", "title": "Cloud"}, "markdown": "c", "summary": ""},
        }

        with patch("src.util.Config.FIRECRAWL_SERVER", "http://cloud"):
            with patch("src.util.FIRECRAWL_API_KEYS", ["cloud-key"]):
                with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
                    with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                        with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                            with patch("src.util.Config.FIRECRAWL_PRIORITY", "CLOUD,SELF"):
                                with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                                    mock_client = MagicMock()
                                    mock_client.post = AsyncMock(return_value=mock_response)
                                    mock_client_cls.return_value.__aenter__.return_value = mock_client

                                    result = await web_fetch_util(url="https://example.com")

                                    # 验证调用的是 CLOUD URL
                                    call_url = mock_client.post.call_args[0][0]
                                    assert "cloud" in call_url

    async def test_empty_priority_defaults_to_self_cloud(self) -> None:
        """测试空优先级使用默认 SELF,CLOUD"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "success": True,
            "data": {"metadata": {"sourceURL": "https://example.com", "title": ""}, "markdown": "", "summary": ""},
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_PRIORITY", "INVALID,VALUES"):
                        with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                            mock_client = MagicMock()
                            mock_client.post = AsyncMock(return_value=mock_response)
                            mock_client_cls.return_value.__aenter__.return_value = mock_client

                            result = await web_fetch_util(url="https://example.com")

        assert result.code == 0

    async def test_self_fails_fallback_to_cloud(self) -> None:
        """测试 SELF 失败后 fallback 到 CLOUD"""
        from src.util import web_fetch_util

        web_fetch_util.cache_clear()

        fail_resp = MagicMock()
        fail_resp.status_code = 500
        fail_response = MagicMock()
        fail_response.raise_for_status = MagicMock(
            side_effect=httpx.HTTPStatusError("Error", request=MagicMock(), response=fail_resp)
        )

        success_response = MagicMock()
        success_response.status_code = 200
        success_response.raise_for_status = MagicMock()
        success_response.json.return_value = {
            "success": True,
            "data": {"metadata": {"sourceURL": "https://example.com", "title": "Cloud"}, "markdown": "ok", "summary": ""},
        }

        with patch("src.util.Config.SELF_FIRECRAWL_SERVER", "http://local"):
            with patch("src.util.Config.SELF_FIRECRAWL_API_KEY", "local-key"):
                with patch("src.util.Config.SELF_FIRECRAWL_TIMEOUT", 30):
                    with patch("src.util.Config.FIRECRAWL_SERVER", "http://cloud"):
                        with patch("src.util.FIRECRAWL_API_KEYS", ["cloud-key"]):
                            with patch("src.util.Config.FIRECRAWL_PRIORITY", "SELF,CLOUD"):
                                with patch("src.util.httpx.AsyncClient") as mock_client_cls:
                                    mock_client = MagicMock()
                                    mock_client.post = AsyncMock(
                                        side_effect=[fail_response, success_response]
                                    )
                                    mock_client_cls.return_value.__aenter__.return_value = mock_client

                                    result = await web_fetch_util(url="https://example.com")

        assert result.code == 0
        assert result.data["title"] == "Cloud"
