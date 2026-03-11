"""测试 /api/paper_search 接口"""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestPaperSearchEndpoint:
    """PaperSearch 学术搜索接口测试"""

    async def test_paper_search_valid_request(
        self,
        client: AsyncClient,
        sample_paper_search_response: list[dict],
    ) -> None:
        """测试有效的搜索请求"""
        mock_result = json.dumps(sample_paper_search_response)

        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = mock_result

            response = await client.post(
                "/api/paper_search",
                json={
                    "q": "machine learning",
                    "platforms": ["OpenAlex", "SemanticScholar"],
                },
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 2

    async def test_paper_search_with_default_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试使用默认平台列表"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test query"},
            )

            assert response.status_code == 200
            # 验证使用了默认平台
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert "platforms" in call_kwargs

    async def test_paper_search_with_custom_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试自定义平台列表"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            platforms = ["OpenAlex", "arXiv", "PubMed"]
            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "platforms": platforms},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["platforms"] == platforms

    async def test_paper_search_with_final_limit(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 final_limit 参数"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "final_limit": 5},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["final_limit"] == 5

    async def test_paper_search_with_summary_enabled(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 summary_enabled 参数"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "summary_enabled": True},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["summary_enabled"] is True

    async def test_paper_search_with_summary_disabled(
        self,
        client: AsyncClient,
    ) -> None:
        """测试禁用摘要生成"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "summary_enabled": False},
            )

            assert response.status_code == 200
            mock_search.assert_called_once()
            call_kwargs = mock_search.call_args.kwargs
            assert call_kwargs["summary_enabled"] is False

    async def test_paper_search_missing_q_field(
        self,
        client: AsyncClient,
    ) -> None:
        """测试缺少必需的 q 字段"""
        response = await client.post(
            "/api/paper_search",
            json={"platforms": ["OpenAlex"]},
        )

        assert response.status_code == 422

    async def test_paper_search_error_handling(
        self,
        client: AsyncClient,
    ) -> None:
        """测试错误处理"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.side_effect = Exception("Search service error")

            response = await client.post(
                "/api/paper_search",
                json={"q": "test"},
            )

            assert response.status_code == 500
            data = response.json()
            assert "detail" in data

    async def test_paper_search_value_error(
        self,
        client: AsyncClient,
    ) -> None:
        """测试参数验证错误 (ValueError) - 现在返回 500"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.side_effect = ValueError("Invalid platform name")

            response = await client.post(
                "/api/paper_search",
                json={"q": "test"},
            )

            # ValueError 被中间件捕获，返回 500
            assert response.status_code == 500
            data = response.json()
            assert "detail" in data

    async def test_paper_search_response_structure(
        self,
        client: AsyncClient,
        sample_paper_search_response: list[dict],
    ) -> None:
        """测试响应结构"""
        mock_result = json.dumps(sample_paper_search_response)

        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = mock_result

            response = await client.post(
                "/api/paper_search",
                json={"q": "test"},
            )

            assert response.status_code == 200
            data = response.json()

            # 验证第一个论文的结构
            first_paper = data[0]
            assert "title" in first_paper
            assert "abstract" in first_paper
            assert "url" in first_paper
            assert "doi" in first_paper
            assert "authors" in first_paper
            assert "pdf_url" in first_paper
            assert "oa_paper_url" in first_paper
            assert "agent_remark" in first_paper
            assert "source_platform" in first_paper

    async def test_paper_search_with_all_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试所有默认平台"""
        all_platforms = [
            "OpenAlex",
            "SemanticScholar",
            "GoogleScholar",
            "arXiv",
            "PubMed",
            "Crossref",
            "InfoXMed",
        ]

        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "platforms": all_platforms},
            )

            assert response.status_code == 200

    async def test_paper_search_empty_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空查询"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": ""},
            )

            assert response.status_code == 200

    async def test_paper_search_with_special_characters(
        self,
        client: AsyncClient,
    ) -> None:
        """测试包含特殊字符的查询"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "machine learning: a review (2024)"},
            )

            assert response.status_code == 200

    async def test_paper_search_with_unicode_query(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 Unicode 查询"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "深度学习 自然语言处理"},
            )

            assert response.status_code == 200

    async def test_paper_search_empty_platforms_list(
        self,
        client: AsyncClient,
    ) -> None:
        """测试空的平台列表"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "platforms": []},
            )

            assert response.status_code == 200
            # 应该使用默认平台

    async def test_paper_search_duplicate_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试重复的平台名称"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={
                    "q": "test",
                    "platforms": ["OpenAlex", "openalex", "SEMANTICSCHOLAR"],
                },
            )

            assert response.status_code == 200
            # 应该对平台进行去重

    async def test_paper_search_final_limit_validation(
        self,
        client: AsyncClient,
    ) -> None:
        """测试 final_limit 边界值"""
        test_limits = [1, 10, 50, 100]

        for limit in test_limits:
            with patch("src.api.paper_search_search_papers") as mock_search:
                mock_search.return_value = "[]"

                response = await client.post(
                    "/api/paper_search",
                    json={"q": "test", "final_limit": limit},
                )

                assert response.status_code == 200

    async def test_paper_search_invalid_final_limit(
        self,
        client: AsyncClient,
    ) -> None:
        """测试无效的 final_limit 值"""
        response = await client.post(
            "/api/paper_search",
            json={"q": "test", "final_limit": 0},
        )

        # Pydantic 验证应该拒绝
        assert response.status_code == 422

    async def test_paper_search_with_whitespace_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试包含空格的平台名称"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "platforms": [" OpenAlex ", "  SemanticScholar  "]},
            )

            assert response.status_code == 200
            # 应该处理空格

    async def test_paper_search_returns_list(
        self,
        client: AsyncClient,
    ) -> None:
        """测试返回的是列表格式"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            response = await client.post(
                "/api/paper_search",
                json={"q": "test"},
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)

    async def test_paper_search_query_too_long(
        self,
        client: AsyncClient,
    ) -> None:
        """测试查询字符串过长 - 返回 400 ValidationError"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            # 创建一个超长查询 (> query_max_chars)
            long_query = "test " * 200  # 远超默认限制

            response = await client.post(
                "/api/paper_search",
                json={"q": long_query},
            )

            # ValidationError (HTTPException) 返回 400
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data

    async def test_paper_search_too_many_platforms(
        self,
        client: AsyncClient,
    ) -> None:
        """测试平台数量过多 - 返回 400 ValidationError"""
        with patch("src.api.paper_search_search_papers") as mock_search:
            mock_search.return_value = "[]"

            # 请求大量平台 (> platforms_max)
            many_platforms = [f"Platform{i}" for i in range(100)]

            response = await client.post(
                "/api/paper_search",
                json={"q": "test", "platforms": many_platforms},
            )

            # ValidationError (HTTPException) 返回 400
            assert response.status_code == 400
            data = response.json()
            assert "detail" in data

