"""测试 /api/serpapi 接口"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestSerpAPIEndpoint:
    """SerpAPI 搜索接口测试"""

    async def test_serpapi_search_with_valid_request(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试有效的搜索请求"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "machine learning", "engine": "google"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 2
            assert data[0]["title"] == "Test Paper Title"
            mock_search.assert_called_once()

    async def test_serpapi_search_with_stable_engine(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试稳定搜索引擎 (google_scholar)"""
        with patch("src.util.serper_search_util") as mock_stable:
            mock_stable.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "deep learning", "engine": "google_scholar"},
            )

            assert response.status_code == 200
            mock_stable.assert_called_once_with(
                query="deep learning", engine="google_scholar", page=1, limit=10
            )

    async def test_serpapi_search_with_realtime_engine(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试实时搜索引擎"""
        with patch("src.util.serper_search_util") as mock_realtime:
            mock_realtime.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "latest news", "engine": "bing"},
            )

            assert response.status_code == 200
            mock_realtime.assert_called_once_with(query="latest news", engine="bing", page=1, limit=10)

    async def test_serpapi_search_default_engine(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试默认引擎"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "test query"},
            )

            assert response.status_code == 200

    async def test_serpapi_search_empty_query(
        self, client: AsyncClient
    ) -> None:
        """测试空查询"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/serpapi",
                json={"q": "", "engine": "google"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    async def test_serpapi_search_error_handling(
        self, client: AsyncClient
    ) -> None:
        """测试错误处理"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.side_effect = Exception("Search service unavailable")

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google"},
            )

            assert response.status_code == 500
            data = response.json()
            assert "detail" in data

    async def test_serpapi_search_missing_q_field(
        self, client: AsyncClient
    ) -> None:
        """测试缺少必需字段 q"""
        response = await client.post(
            "/api/serpapi",
            json={"engine": "google"},
        )

        # Pydantic 验证错误
        assert response.status_code == 422

    async def test_serpapi_search_with_special_characters(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试包含特殊字符的查询"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/serpapi",
                json={
                    "q": 'machine learning & AI: "a review" (2024)',
                    "engine": "google",
                },
            )

            assert response.status_code == 200
            mock_search.assert_called_once()

    async def test_serpapi_response_structure(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试响应结构"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google"},
            )

            assert response.status_code == 200
            data = response.json()

            # 验证第一个结果的结构
            first_result = data[0]
            assert "position" in first_result
            assert "title" in first_result
            assert "link" in first_result
            assert "snippet" in first_result

    async def test_serpapi_search_with_different_engines(
        self, client: AsyncClient
    ) -> None:
        """测试不同的搜索引擎"""
        engines = ["google", "google_light", "google_patents", "google_scholar"]

        for engine in engines:
            with patch("src.util.serper_search_util") as mock_search:
                mock_search.return_value = []

                response = await client.post(
                    "/api/serpapi",
                    json={"q": "test", "engine": engine},
                )

                assert response.status_code == 200

    async def test_serpapi_search_returns_list(
        self, client: AsyncClient
    ) -> None:
        """测试返回的是列表格式"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    async def test_serpapi_search_with_long_query(
        self, client: AsyncClient
    ) -> None:
        """测试长查询字符串"""
        long_query = "machine learning " * 50  # 约 1600 字符

        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/serpapi",
                json={"q": long_query, "engine": "google"},
            )

            assert response.status_code == 200

    async def test_serpapi_search_with_page_param(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试分页参数 page"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google", "page": 2},
            )

            assert response.status_code == 200
            # 验证 page 参数被传递
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs.get("page") == 2

    async def test_serpapi_search_with_limit_param(
        self, client: AsyncClient
    ) -> None:
        """测试限制数量参数 limit"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google", "limit": 20},
            )

            assert response.status_code == 200
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs.get("limit") == 20

    async def test_serpapi_search_with_page_and_limit(
        self, client: AsyncClient
    ) -> None:
        """测试同时使用 page 和 limit 参数"""
        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google", "page": 3, "limit": 50},
            )

            assert response.status_code == 200
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs.get("page") == 3
            assert call_kwargs.get("limit") == 50

    async def test_serpapi_search_page_validation(
        self, client: AsyncClient
    ) -> None:
        """测试 page 参数验证（必须 >= 1）"""
        response = await client.post(
            "/api/serpapi",
            json={"q": "test", "engine": "google", "page": 0},
        )

        # Pydantic 验证错误
        assert response.status_code == 422

    async def test_serpapi_search_limit_validation(
        self, client: AsyncClient
    ) -> None:
        """测试 limit 参数验证（必须 1-100）"""
        # 超过最大值
        response = await client.post(
            "/api/serpapi",
            json={"q": "test", "engine": "google", "limit": 101},
        )
        assert response.status_code == 422

        # 小于最小值
        response = await client.post(
            "/api/serpapi",
            json={"q": "test", "engine": "google", "limit": 0},
        )
        assert response.status_code == 422

    async def test_serpapi_search_default_page_limit(
        self, client: AsyncClient, sample_serpapi_response: dict
    ) -> None:
        """测试默认的 page 和 limit 值"""
        from src.util import stable_search, realtime_search
        # 清除缓存以确保调用底层函数
        stable_search.cache_clear()
        realtime_search.cache_clear()

        with patch("src.util.serper_search_util") as mock_search:
            mock_search.return_value = sample_serpapi_response["organic_results"]

            response = await client.post(
                "/api/serpapi",
                json={"q": "test", "engine": "google"},
            )

            assert response.status_code == 200
            call_kwargs = mock_search.call_args.kwargs
            # 默认 page=1
            assert call_kwargs.get("page") == 1
            # 默认 limit=10 (SerpAPISearchRequest 中定义的默认值)
            assert call_kwargs.get("limit") == 10
