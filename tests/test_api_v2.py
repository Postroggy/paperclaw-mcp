"""测试 /api/v2/* 接口"""
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from src.config import Config
from src.error_codes import ErrorCode


@pytest.mark.asyncio
class TestWebSearchV2Endpoint:
    """WebSearch v2 网络搜索接口测试"""

    async def test_web_search_valid_request(
        self,
        client: AsyncClient,
    ) -> None:
        """测试有效的搜索请求"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": [
                {
                    "url": "https://example.com",
                    "title": "Example",
                    "markdown": "Content",
                    "summary": "Summary"
                }
            ]
        }

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)) as mock_search:
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test query"},
            )

            assert response.status_code == 200
            data = response.json()
            assert "code" in data
            assert "msg" in data
            assert "data" in data

    async def test_web_search_with_sources(
        self,
        client: AsyncClient,
    ) -> None:
        """测试指定数据源"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)) as mock_search:
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test", "sources": ["web"]},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()

    async def test_web_search_with_limit(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 limit 参数"""
        mock_response = {"code": 0, "msg": "ok", "data": []}

        with patch("src.api_v2.web_search_util", new=AsyncMock(return_value=mock_response)) as mock_search:
            response = await client.post(
                "/api/v2/web_search",
                json={"query": "test", "limit": 5},
            )

            assert response.status_code == 200

    async def test_web_search_missing_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试缺少 query 参数"""
        response = await client.post(
            "/api/v2/web_search",
            json={},
        )

        assert response.status_code == 422

    async def test_web_search_empty_query(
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

    async def test_web_search_unicode_query(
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

    async def test_web_search_special_characters(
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


@pytest.mark.asyncio
class TestPatentSearchV2Endpoint:
    """PatentSearch v2 专利搜索接口测试"""

    async def test_patent_search_valid_request(
        self,
        client: AsyncClient,
        sample_patent_search_response: list,
    ) -> None:
        """测试有效的搜索请求"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=sample_patent_search_response)) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "Angiopep-2 LRP1"},
            )

            assert response.status_code == 200
            data = response.json()
            assert "code" in data
            assert "msg" in data
            assert "data" in data
            assert data["code"] == 0

    async def test_patent_search_with_custom_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试自定义平台列表"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            platforms = ["google_patents"]
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "platforms": platforms},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()

    async def test_patent_search_with_limit(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 limit 参数"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "limit": 20},
            )

            assert response.status_code == 200

    async def test_patent_search_with_enable_rerank_true(
        self,
        client: AsyncClient,
    ) -> None:
        """测试启用重排序"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "enable_rerank": True},
            )

            assert response.status_code == 200

    async def test_patent_search_with_enable_rerank_false(
        self,
        client: AsyncClient,
    ) -> None:
        """测试禁用重排序"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "enable_rerank": False},
            )

            assert response.status_code == 200

    async def test_patent_search_with_enable_summary_true(
        self,
        client: AsyncClient,
    ) -> None:
        """测试启用摘要生成"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "enable_summary": True},
            )

            assert response.status_code == 200

    async def test_patent_search_with_enable_summary_false(
        self,
        client: AsyncClient,
    ) -> None:
        """测试禁用摘要生成"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "enable_summary": False},
            )

            assert response.status_code == 200

    async def test_patent_search_missing_query_field(
        self,
        client: AsyncClient,
    ) -> None:
        """测试缺少必需的 query 字段"""
        response = await client.post(
            "/api/v2/patent_search",
            json={"platforms": ["google_patents"]},
        )

        assert response.status_code == 422

    async def test_patent_search_error_handling(
        self,
        client: AsyncClient,
    ) -> None:
        """测试错误处理"""
        with patch("src.api_v2.search_patents", new=AsyncMock(side_effect=Exception("Search error"))):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 500

    async def test_patent_search_response_structure(
        self,
        client: AsyncClient,
        sample_patent_search_response: list,
    ) -> None:
        """测试响应结构"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=sample_patent_search_response)):
            response = await client.post(
                "/api/v2/patent_search",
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

    async def test_patent_search_empty_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空查询"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": ""},
            )

            assert response.status_code == 200

    async def test_patent_search_with_special_characters(
        self,
        client: AsyncClient,
    ) -> None:
        """测试包含特殊字符的查询"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "LRP1-targeting: a review (2024)"},
            )

            assert response.status_code == 200

    async def test_patent_search_with_unicode_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 Unicode 查询"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "纳米材料 专利申请"},
            )

            assert response.status_code == 200

    async def test_patent_search_limit_boundary_values(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 limit 边界值"""
        test_limits = [1, 10, 25, 50]

        for limit in test_limits:
            with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
                response = await client.post(
                    "/api/v2/patent_search",
                    json={"query": "test", "limit": limit},
                )

                assert response.status_code == 200

    async def test_patent_search_invalid_limit_too_high(
        self,
        client: AsyncClient,
    ) -> None:
        """测试无效的 limit 值 (超过最大值)"""
        response = await client.post(
            "/api/v2/patent_search",
            json={"query": "test", "limit": 100},
        )

        # Pydantic 验证应该拒绝
        assert response.status_code == 422

    async def test_patent_search_invalid_limit_zero(
        self,
        client: AsyncClient,
    ) -> None:
        """测试无效的 limit 值 (0)"""
        response = await client.post(
            "/api/v2/patent_search",
            json={"query": "test", "limit": 0},
        )

        # Pydantic 验证应该拒绝
        assert response.status_code == 422

    async def test_patent_search_with_all_options(
        self,
        client: AsyncClient,
    ) -> None:
        """测试所有参数组合"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
            response = await client.post(
                "/api/v2/patent_search",
                json={
                    "query": "test patent",
                    "platforms": ["google_patents"],
                    "limit": 15,
                    "enable_rerank": True,
                    "enable_summary": True,
                },
            )

            assert response.status_code == 200

    async def test_patent_search_returns_list(
        self,
        client: AsyncClient,
    ) -> None:
        """测试返回的是列表格式"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data["data"], list)

    async def test_patent_search_empty_results(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空结果"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "nonexistent patent xyz"},
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data["data"]) == 0

    async def test_patent_search_with_multiple_results(
        self,
        client: AsyncClient,
    ) -> None:
        """测试多个结果"""
        mock_results = [
            {
                "title": f"Patent {i}",
                "abstract": f"Abstract {i}",
                "url": f"https://patents.example.com/{i}",
                "patent_number": f"US12345{i}",
                "application_number": f"US202201234{i}",
                "assignee": "Tech Corp",
                "inventors": "Inventor One",
                "pdf_url": f"https://patents.example.com/{i}.pdf",
                "agent_remark": f"Summary {i}",
                "source_platform": "google_patents",
            }
            for i in range(1, 11)
        ]

        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=mock_results)):
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test", "limit": 10},
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data["data"]) == 10

    async def test_patent_search_default_values(
        self,
        client: AsyncClient,
    ) -> None:
        """测试默认参数值"""
        with patch("src.api_v2.search_patents", new=AsyncMock(return_value=[])) as mock_search:
            response = await client.post(
                "/api/v2/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()

    async def test_patent_search_service_disabled(
        self,
        client: AsyncClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """测试专利搜索功能被禁用时返回错误"""
        # 使用 monkeypatch 直接修改 Config 类属性
        monkeypatch.setattr(Config, "PATENTSEARCH_ENABLED", False)

        response = await client.post(
            "/api/v2/patent_search",
            json={"query": "test"},
        )

        # V2APIError 会被异常处理器转换为 HTTP 200 + v2 格式响应
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == ErrorCode.FEATURE_DISABLED
        assert data["msg"] == "功能未启用"
        assert data["data"] == []


@pytest.mark.asyncio
class TestWebFetchV2Endpoint:
    """WebFetch v2 爬取接口测试"""

    async def test_web_fetch_valid_request(
        self,
        client: AsyncClient,
    ) -> None:
        """测试有效的爬取请求"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {
                "url": "https://example.com",
                "title": "Example",
                "markdown": "# Content",
                "summary": "Summary",
            },
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_fetch",
                json={"url": "https://example.com"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["code"] == 0
            assert data["msg"] == "ok"
            assert data["data"]["url"] == "https://example.com"
            assert data["data"]["title"] == "Example"

    async def test_web_fetch_missing_url(
        self,
        client: AsyncClient,
    ) -> None:
        """测试缺少 url 参数"""
        response = await client.post(
            "/api/v2/web_fetch",
            json={},
        )

        assert response.status_code == 422

    async def test_web_fetch_with_custom_formats(
        self,
        client: AsyncClient,
    ) -> None:
        """测试自定义 formats 参数"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {"url": "https://example.com", "title": "", "markdown": "", "summary": ""},
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)) as mock_fetch:
            response = await client.post(
                "/api/v2/web_fetch",
                json={
                    "url": "https://example.com",
                    "formats": ["markdown"],
                },
            )

            assert response.status_code == 200
            # 验证 web_fetch_util 被调用时 formats 为逗号分隔字符串
            call_kwargs = mock_fetch.call_args[1]
            assert call_kwargs["formats"] == "markdown"

    async def test_web_fetch_with_only_main_content_false(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 only_main_content=false 参数"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {"url": "https://example.com", "title": "", "markdown": "full page", "summary": ""},
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)) as mock_fetch:
            response = await client.post(
                "/api/v2/web_fetch",
                json={
                    "url": "https://example.com",
                    "only_main_content": False,
                },
            )

            assert response.status_code == 200
            call_kwargs = mock_fetch.call_args[1]
            assert call_kwargs["only_main_content"] is False

    async def test_web_fetch_default_formats(
        self,
        client: AsyncClient,
    ) -> None:
        """测试默认 formats 参数传递"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {"url": "https://example.com", "title": "", "markdown": "", "summary": ""},
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)) as mock_fetch:
            response = await client.post(
                "/api/v2/web_fetch",
                json={"url": "https://example.com"},
            )

            assert response.status_code == 200
            call_kwargs = mock_fetch.call_args[1]
            # 默认 formats 为 ["markdown", "summary"] → "markdown,summary"
            assert call_kwargs["formats"] == "markdown,summary"

    async def test_web_fetch_null_formats_uses_default(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 formats=null 时使用默认值"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {"url": "https://example.com", "title": "", "markdown": "", "summary": ""},
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)) as mock_fetch:
            response = await client.post(
                "/api/v2/web_fetch",
                json={"url": "https://example.com", "formats": None},
            )

            assert response.status_code == 200
            call_kwargs = mock_fetch.call_args[1]
            assert call_kwargs["formats"] == "markdown,summary"

    async def test_web_fetch_response_data_is_dict(
        self,
        client: AsyncClient,
    ) -> None:
        """测试响应 data 为字典而非列表"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {
                "url": "https://example.com",
                "title": "Test Title",
                "markdown": "# Content",
                "summary": "Summary",
            },
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_fetch",
                json={"url": "https://example.com"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data["data"], dict)
            assert "url" in data["data"]
            assert "title" in data["data"]

    async def test_web_fetch_error_handling(
        self,
        client: AsyncClient,
    ) -> None:
        """测试爬取错误处理"""
        with patch("src.api_v2.web_fetch_util", new=AsyncMock(side_effect=Exception("Fetch error"))):
            response = await client.post(
                "/api/v2/web_fetch",
                json={"url": "https://example.com"},
            )

            assert response.status_code == 500

    async def test_web_fetch_unicode_url(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 Unicode URL"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {"url": "https://example.com/页面", "title": "中文标题", "markdown": "", "summary": ""},
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)):
            response = await client.post(
                "/api/v2/web_fetch",
                json={"url": "https://example.com/页面"},
            )

            assert response.status_code == 200

    async def test_web_fetch_all_params(
        self,
        client: AsyncClient,
    ) -> None:
        """测试所有参数组合"""
        mock_response = {
            "code": 0,
            "msg": "ok",
            "data": {"url": "https://example.com", "title": "", "markdown": "", "summary": ""},
        }

        with patch("src.api_v2.web_fetch_util", new=AsyncMock(return_value=mock_response)) as mock_fetch:
            response = await client.post(
                "/api/v2/web_fetch",
                json={
                    "url": "https://example.com",
                    "only_main_content": True,
                    "formats": ["markdown", "summary", "html"],
                },
            )

            assert response.status_code == 200
            call_kwargs = mock_fetch.call_args[1]
            assert call_kwargs["url"] == "https://example.com"
            assert call_kwargs["only_main_content"] is True
            assert call_kwargs["formats"] == "markdown,summary,html"
