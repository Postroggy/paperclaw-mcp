"""测试 /api/patent_search 接口"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient
from fastapi import HTTPException


@pytest.mark.asyncio
class TestPatentSearchEndpoint:
    """PatentSearch 专利搜索接口测试"""

    async def test_patent_search_valid_request(
        self,
        client: AsyncClient,
        sample_patent_search_response: list[dict],
    ) -> None:
        """测试有效的搜索请求"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = sample_patent_search_response

            response = await client.post(
                "/api/patent_search",
                json={"query": "Angiopep-2 LRP1"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 1

    async def test_patent_search_with_custom_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试自定义平台列表"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            platforms = ["google_patents"]
            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "platforms": platforms},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["platforms"] == platforms

    async def test_patent_search_with_limit(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 limit 参数"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "limit": 20},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["limit"] == 20

    async def test_patent_search_with_enable_rerank_true(
        self,
        client: AsyncClient,
    ) -> None:
        """测试启用重排序"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "enable_rerank": True},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["enable_rerank"] is True

    async def test_patent_search_with_enable_rerank_false(
        self,
        client: AsyncClient,
    ) -> None:
        """测试禁用重排序"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "enable_rerank": False},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["enable_rerank"] is False

    async def test_patent_search_with_enable_summary_true(
        self,
        client: AsyncClient,
    ) -> None:
        """测试启用摘要生成"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "enable_summary": True},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["enable_summary"] is True

    async def test_patent_search_with_enable_summary_false(
        self,
        client: AsyncClient,
    ) -> None:
        """测试禁用摘要生成"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "enable_summary": False},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["enable_summary"] is False

    async def test_patent_search_missing_query_field(
        self,
        client: AsyncClient,
    ) -> None:
        """测试缺少必需的 query 字段"""
        response = await client.post(
            "/api/patent_search",
            json={"platforms": ["google_patents"]},
        )

        assert response.status_code == 422

    async def test_patent_search_error_handling(
        self,
        client: AsyncClient,
    ) -> None:
        """测试错误处理"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.side_effect = Exception("Search service error")

            response = await client.post(
                "/api/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 500
            data = response.json()
            assert "detail" in data

    async def test_patent_search_response_structure(
        self,
        client: AsyncClient,
        sample_patent_search_response: list[dict],
    ) -> None:
        """测试响应结构"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = sample_patent_search_response

            response = await client.post(
                "/api/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 200
            data = response.json()

            # 验证第一个专利的结构
            first_patent = data[0]
            assert "title" in first_patent
            assert "abstract" in first_patent
            assert "url" in first_patent
            assert "patent_number" in first_patent
            assert "application_number" in first_patent
            assert "assignee" in first_patent
            assert "inventors" in first_patent
            assert "pdf_url" in first_patent
            assert "agent_remark" in first_patent
            assert "source_platform" in first_patent

    async def test_patent_search_empty_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空查询"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": ""},
            )

            assert response.status_code == 200

    async def test_patent_search_with_special_characters(
        self,
        client: AsyncClient,
    ) -> None:
        """测试包含特殊字符的查询"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "LRP1-targeting: a review (2024)"},
            )

            assert response.status_code == 200

    async def test_patent_search_with_unicode_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 Unicode 查询"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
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
            with patch("src.api.search_patents") as mock_search:
                mock_search.return_value = []

                response = await client.post(
                    "/api/patent_search",
                    json={"query": "test", "limit": limit},
                )

                assert response.status_code == 200

    async def test_patent_search_invalid_limit_too_high(
        self,
        client: AsyncClient,
    ) -> None:
        """测试无效的 limit 值 (超过最大值)"""
        response = await client.post(
            "/api/patent_search",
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
            "/api/patent_search",
            json={"query": "test", "limit": 0},
        )

        # Pydantic 验证应该拒绝
        assert response.status_code == 422

    async def test_patent_search_with_all_options(
        self,
        client: AsyncClient,
    ) -> None:
        """测试所有参数组合"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={
                    "query": "test patent",
                    "platforms": ["google_patents"],
                    "limit": 15,
                    "enable_rerank": True,
                    "enable_summary": True,
                },
            )

            assert response.status_code == 200
            mock_search.assert_called_once()

    async def test_patent_search_returns_list(
        self,
        client: AsyncClient,
    ) -> None:
        """测试返回的是列表格式"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    async def test_patent_search_empty_results(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空结果"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "nonexistent patent xyz"},
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data) == 0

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

        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = mock_results

            response = await client.post(
                "/api/patent_search",
                json={"query": "test", "limit": 10},
            )

            assert response.status_code == 200
            data = response.json()
            assert len(data) == 10

    async def test_patent_search_default_values(
        self,
        client: AsyncClient,
    ) -> None:
        """测试默认参数值"""
        with patch("src.api.search_patents") as mock_search:
            mock_search.return_value = []

            response = await client.post(
                "/api/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            # 验证默认值
            assert call_kwargs["limit"] == 10
            assert call_kwargs["enable_rerank"] is False
            assert call_kwargs["enable_summary"] is False

    async def test_patent_search_service_disabled(
        self,
        client: AsyncClient,
    ) -> None:
        """测试专利搜索功能被禁用时返回 503"""
        with patch("src.api.Config.PATENTSEARCH_ENABLED", False):
            response = await client.post(
                "/api/patent_search",
                json={"query": "test"},
            )

            assert response.status_code == 503
            data = response.json()
            assert "未启用" in data["detail"] or "disabled" in data["detail"].lower()

    async def test_patent_search_http_exception_reraise(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 HTTPException 被重新抛出"""
        with patch("src.api.search_patents") as mock_search:
            # 模拟抛出 HTTPException
            mock_search.side_effect = HTTPException(
                status_code=400,
                detail="Invalid query parameter"
            )

            response = await client.post(
                "/api/patent_search",
                json={"query": "test"},
            )

            # 应该直接返回原始的 HTTPException
            assert response.status_code == 400
            data = response.json()
            assert "Invalid query parameter" in data["detail"]
