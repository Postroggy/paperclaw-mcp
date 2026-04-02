"""测试 WebSearch 工具函数和 API 端点"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient, HTTPStatusError, ConnectError, TimeoutException

from src.error_codes import ErrorCode
from src.exceptions import V2APIError
from src.model import WebSearchRequest, WebSearchResultItem
from src.util import web_search_util


@pytest.mark.asyncio
class TestWebSearchUtil:
    """WebSearch 工具函数测试"""

    async def test_web_search_util_basic_success(self) -> None:
        """测试基本搜索成功"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [
                    {
                        "url": "https://example.com/1",
                        "title": "Result 1",
                        "markdown": "Content 1",
                        "summary": "Summary 1"
                    },
                    {
                        "url": "https://example.com/2",
                        "title": "Result 2",
                        "markdown": "Content 2",
                        "summary": "Summary 2"
                    },
                ],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="test query",
                        sources="web",
                        limit=10,
                        only_main_content=True,
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    assert result_dict["msg"] == "ok"
                    assert len(result_dict["data"]) == 2

    async def test_web_search_util_with_news_source(self) -> None:
        """测试包含新闻源的搜索"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [],
                "news": [
                    {
                        "url": "https://news.example.com/1",
                        "title": "News 1",
                        "markdown": "News content 1",
                        "summary": "News summary 1"
                    },
                ]
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="news test",
                        sources="news",
                        limit=5,
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    assert len(result_dict["data"]) == 1

    async def test_web_search_util_combined_sources(self) -> None:
        """测试组合多个数据源"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [
                    {
                        "url": "https://web.example.com/1",
                        "title": "Web 1",
                        "markdown": "Web content",
                        "summary": "Web summary"
                    }
                ],
                "news": [
                    {
                        "url": "https://news.example.com/1",
                        "title": "News 1",
                        "markdown": "News content",
                        "summary": "News summary"
                    }
                ]
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="combined test",
                        sources="web,news",
                        limit=10,
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    assert len(result_dict["data"]) == 2

    async def test_web_search_util_404_error(self) -> None:
        """测试 404 错误"""
        mock_response = AsyncMock()
        mock_response.status_code = 404

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.side_effect = HTTPStatusError(
                "Not found", request=MagicMock(), response=mock_response
            )
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    with pytest.raises(V2APIError) as exc_info:
                        await web_search_util(query="test", sources="web")

                    assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR

    async def test_web_search_util_413_error(self) -> None:
        """测试 413 文件过大错误"""
        mock_response = AsyncMock()
        mock_response.status_code = 413

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.side_effect = HTTPStatusError(
                "File too large", request=MagicMock(), response=mock_response
            )
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    with pytest.raises(V2APIError) as exc_info:
                        await web_search_util(query="test", sources="web")

                    assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR

    async def test_web_search_util_connect_error(self) -> None:
        """测试连接错误"""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.side_effect = ConnectError("Connection failed")
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    with pytest.raises(V2APIError) as exc_info:
                        await web_search_util(query="test", sources="web")

                    assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR

    async def test_web_search_util_timeout_error(self) -> None:
        """测试超时错误"""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.side_effect = TimeoutException("Request timeout")
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    with pytest.raises(V2APIError) as exc_info:
                        await web_search_util(query="test", sources="web")

                    assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR

    async def test_web_search_util_no_config(self) -> None:
        """测试没有配置时抛出错误"""
        with patch("src.util.Config") as mock_config:
            mock_config.FIRECRAWL_SERVER = None
            mock_config.SELF_FIRECRAWL_SERVER = None
            mock_config.FIRECRAWL_PRIORITY = ""

            with patch("src.util.FIRECRAWL_API_KEYS", []):
                mock_config.REALTIME_CACHE_MAXSIZE = 100
                mock_config.REALTIME_CACHE_TTL = 300

                with pytest.raises(V2APIError) as exc_info:
                    await web_search_util(query="test", sources="web")

                assert exc_info.value.code == ErrorCode.FIRECRAWL_CONFIG_ERROR

    async def test_web_search_util_all_configs_fail(self) -> None:
        """测试所有配置都失败"""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.side_effect = Exception("Connection failed")
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["key1", "key2"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    with pytest.raises(V2APIError) as exc_info:
                        await web_search_util(query="test", sources="web")

                    assert exc_info.value.code == ErrorCode.FIRECRAWL_SCRAPE_ERROR

    async def test_web_search_util_empty_results(self) -> None:
        """测试空结果"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="test",
                        sources="web",
                        limit=10,
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    assert len(result_dict["data"]) == 0

    async def test_web_search_util_empty_sources(self) -> None:
        """测试空 sources 字符串"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="test",
                        sources="",  # 空字符串
                        limit=10,
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0

    async def test_web_search_util_only_main_content_false(self) -> None:
        """测试 only_main_content=False"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [
                    {
                        "url": "https://example.com/1",
                        "title": "Result",
                        "markdown": "Content",
                        "summary": "Summary"
                    }
                ],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="test",
                        sources="web",
                        limit=10,
                        only_main_content=False,
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0

    async def test_web_search_util_unicode_query(self) -> None:
        """测试 Unicode 查询"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="人工智能搜索",
                        sources="web",
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0

    async def test_web_search_util_with_location(self) -> None:
        """测试指定 location 参数"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="test",
                        sources="web",
                        location="USA",
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    # 验证请求体中包含 location
                    call_args = mock_client.post.call_args
                    payload = call_args[1]["json"]
                    assert payload["location"] == "USA"

    async def test_web_search_util_chinese_query_auto_location(self) -> None:
        """测试中文查询自动添加 China location"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="中文搜索",
                        sources="web",
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    # 验证请求体中自动添加了 location: China
                    call_args = mock_client.post.call_args
                    payload = call_args[1]["json"]
                    assert payload["location"] == "China"

    async def test_web_search_util_result_without_markdown(self) -> None:
        """测试不包含 markdown 的结果（只有 description/snippet）"""
        mock_response_data = {
            "success": True,
            "data": {
                "web": [
                    {
                        "url": "https://example.com/1",
                        "title": "Result",
                        "description": "A brief description"
                    }
                ],
                "news": []
            }
        }

        mock_response = AsyncMock(spec=["json", "raise_for_status"])
        mock_response.status_code = 200
        mock_response.json.return_value = mock_response_data
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.__aenter__.return_value = mock_client
            mock_client.__aexit__.return_value = None
            mock_client.post.return_value = mock_response
            mock_client_class.return_value = mock_client

            with patch("src.util.Config") as mock_config:
                with patch("src.util.FIRECRAWL_API_KEYS", ["test_key"]):
                    mock_config.FIRECRAWL_SERVER = "https://api.firecrawl.io"
                    mock_config.FIRECRAWL_TIMEOUT = 30
                    mock_config.FIRECRAWL_PRIORITY = "CLOUD"
                    mock_config.SELF_FIRECRAWL_SERVER = None
                    mock_config.REALTIME_CACHE_MAXSIZE = 100
                    mock_config.REALTIME_CACHE_TTL = 300

                    result = await web_search_util(
                        query="test",
                        sources="web",
                    )

                    result_dict = result.model_dump()
                    assert result_dict["code"] == 0
                    assert len(result_dict["data"]) == 1
                    assert result_dict["data"][0]["markdown"] == ""
                    assert result_dict["data"][0]["summary"] == "A brief description"


@pytest.mark.unit
class TestWebSearchModels:
    """WebSearch 模型测试"""

    def test_web_search_request_valid(self) -> None:
        """测试有效的 WebSearchRequest"""
        request = WebSearchRequest(
            query="test query",
            sources=["web", "news"],
            limit=10,
            only_main_content=True
        )

        assert request.query == "test query"
        assert request.sources == ["web", "news"]
        assert request.limit == 10
        assert request.only_main_content is True

    def test_web_search_request_defaults(self) -> None:
        """测试默认值"""
        request = WebSearchRequest(query="test")

        assert request.query == "test"
        assert request.sources == ["web", "news"]
        assert request.limit == 10
        assert request.only_main_content is True

    def test_web_search_request_validation(self) -> None:
        """测试参数验证"""
        # limit 过小
        with pytest.raises(ValueError):
            WebSearchRequest(query="test", limit=0)

        # limit 过大
        with pytest.raises(ValueError):
            WebSearchRequest(query="test", limit=101)

    def test_web_search_result_item(self) -> None:
        """测试 WebSearchResultItem"""
        item = WebSearchResultItem(
            url="https://example.com",
            title="Example",
            markdown="# Content",
            summary="Summary"
        )

        assert item.url == "https://example.com"
        assert item.title == "Example"
        assert item.markdown == "# Content"
        assert item.summary == "Summary"

    def test_web_search_result_item_model_dump(self) -> None:
        """测试 model_dump 方法"""
        item = WebSearchResultItem(
            url="https://example.com",
            title="Example",
            markdown="Content",
        )

        data = item.model_dump()

        assert data["url"] == "https://example.com"
        assert data["title"] == "Example"
        assert isinstance(data, dict)


@pytest.mark.asyncio
class TestWebSearchAPIEndpoint:
    """WebSearch API 端点测试"""

    async def test_web_search_api_valid_request(
        self,
        client: AsyncClient,
    ) -> None:
        """测试有效的 API 请求"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": [
                {
                    "url": "https://example.com/1",
                    "title": "Result 1",
                    "markdown": "Content 1",
                    "summary": "Summary 1"
                }
            ]
        }

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test query"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["code"] == 0
            assert "data" in data

    async def test_web_search_api_with_sources(
        self,
        client: AsyncClient,
    ) -> None:
        """测试指定数据源"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test", "sources": ["web"]},
            )

            assert response.status_code == 200

    async def test_web_search_api_with_limit(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 limit 参数"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test", "limit": 20},
            )

            assert response.status_code == 200

    async def test_web_search_api_missing_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试缺少 query 参数"""
        response = await client.post(
            "/api/v2/web_search",
            json={},
        )

        assert response.status_code == 422

    async def test_web_search_api_empty_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空查询"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": ""},
            )

            assert response.status_code == 200

    async def test_web_search_api_special_characters(
        self,
        client: AsyncClient,
    ) -> None:
        """测试特殊字符"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test: (1+1) = 2"},
            )

            assert response.status_code == 200

    async def test_web_search_api_unicode_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 Unicode 查询"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "搜索测试"},
            )

            assert response.status_code == 200

    async def test_web_search_api_response_structure(
        self,
        client: AsyncClient,
    ) -> None:
        """测试响应结构"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": [
                {
                    "url": "https://example.com",
                    "title": "Example",
                    "markdown": "# Content",
                    "summary": "Summary"
                }
            ]
        }

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test"},
            )

            assert response.status_code == 200
            data = response.json()

            # 验证 v2 标准响应格式
            assert "code" in data
            assert "msg" in data
            assert "data" in data
            assert data["code"] == 0
            assert isinstance(data["data"], list)
