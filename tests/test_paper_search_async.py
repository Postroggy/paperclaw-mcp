"""测试 src/paper_search/search.py 模块的异步函数"""
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.paper_search.config import Settings
from src.paper_search.http_client import HTTPClient
from src.paper_search.models import Paper
from src.paper_search.search import (
    _run_searchers,
    _embedding_rank,
    _rerank_rank,
    _fill_oa_paper_urls,
    _fill_agent_remarks,
)


# ============================================================================
# _run_searchers Tests
# ============================================================================


class TestRunSearchers:
    """测试 _run_searchers 函数"""

    @pytest.mark.asyncio
    async def test_run_searchers_basic(self) -> None:
        """测试基本搜索功能"""
        from src.paper_search.platforms import resolve_platform

        settings = Settings(per_platform=5, final_limit=10)

        mock_client = MagicMock(spec=HTTPClient)

        # Mock arxiv 搜索器
        async def mock_arxiv(client, query, limit, settings):
            return [
                Paper(
                    title=f"ArXiv Paper {i}",
                    abstract=f"Abstract {i}",
                    url=f"https://arxiv.org/{i}",
                    doi=f"10.1234/arxiv.{i}",
                    authors=f"Author {i}",
                    source_platform="arxiv",
                )
                for i in range(limit)
            ]

        with patch("src.paper_search.search.resolve_platform") as mock_resolve:
            mock_resolve.return_value = mock_arxiv

            result = await _run_searchers(
                mock_client, query="test query", platforms=["arxiv"], settings=settings
            )

            assert len(result) == 5
            assert all(p.source_platform == "arxiv" for p in result)

    @pytest.mark.asyncio
    async def test_run_searchers_empty_platforms(self) -> None:
        """测试空平台列表"""
        settings = Settings()
        mock_client = MagicMock(spec=HTTPClient)

        with patch("src.paper_search.search.resolve_platform") as mock_resolve:
            mock_resolve.return_value = None

            result = await _run_searchers(
                mock_client, query="test", platforms=[], settings=settings
            )

            assert result == []

    @pytest.mark.asyncio
    async def test_run_searchers_with_exception(self) -> None:
        """测试搜索器抛出异常"""
        settings = Settings()

        mock_client = MagicMock(spec=HTTPClient)

        async def failing_searcher(client, query, limit, settings):
            raise ValueError("Search failed")

        with patch("src.paper_search.search.resolve_platform") as mock_resolve:
            mock_resolve.return_value = failing_searcher

            # 应该优雅地处理异常，返回空列表
            result = await _run_searchers(
                mock_client, query="test", platforms=["test"], settings=settings
            )

            assert result == []

    @pytest.mark.asyncio
    async def test_run_searchers_duplicate_platforms(self) -> None:
        """测试去重平台"""
        settings = Settings()

        mock_client = MagicMock(spec=HTTPClient)

        call_count = 0

        async def mock_searcher(client, query, limit, settings):
            nonlocal call_count
            call_count += 1
            return [
                Paper(
                    title="Paper",
                    abstract="Abstract",
                    url="https://test.com",
                    doi="10.1234/test",
                    authors="Author",
                    source_platform="test",
                )
            ]

        with patch("src.paper_search.search.resolve_platform") as mock_resolve:
            mock_resolve.return_value = mock_searcher

            result = await _run_searchers(
                mock_client,
                query="test",
                platforms=["test", "Test", "TEST"],
                settings=settings,
            )

            # 只应该调用一次（去重）
            assert call_count == 1
            assert len(result) == 1


# ============================================================================
# _embedding_rank Tests
# ============================================================================


class TestEmbeddingRank:
    """测试 _embedding_rank 函数"""

    @pytest.mark.asyncio
    async def test_embedding_rank_empty_papers(self) -> None:
        """测试空论文列表"""
        settings = Settings()
        mock_client = MagicMock(spec=HTTPClient)

        result, applied = await _embedding_rank(
            mock_client, query="test", papers=[], limit=10, settings=settings
        )

        assert result == []
        assert applied is False

    @pytest.mark.asyncio
    async def test_embedding_rank_no_llm_config(self) -> None:
        """测试无 LLM 配置时回退到简单排序"""
        settings = Settings(llm_base_url="", llm_api_key="")

        papers = [
            Paper(
                title="Machine Learning Paper",
                abstract="About ML",
                url="https://test.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="test",
            ),
            Paper(
                title="Other Paper",
                abstract="Different",
                url="https://other.com",
                doi="10.5678/other",
                authors="Author",
                source_platform="test",
            ),
        ]

        mock_client = MagicMock(spec=HTTPClient)

        result, applied = await _embedding_rank(
            mock_client, query="machine learning", papers=papers, limit=10, settings=settings
        )

        # 应该回退到简单排序
        assert len(result) == 2
        assert applied is False
        # "machine learning" 在标题中应该排在前面
        assert "machine" in result[0].title.lower()

    @pytest.mark.asyncio
    async def test_embedding_rank_empty_query(self) -> None:
        """测试空查询"""
        settings = Settings()

        papers = [
            Paper(
                title="Paper 1",
                abstract="Abstract 1",
                url="https://test1.com",
                doi="10.1234/test1",
                authors="Author",
                source_platform="test",
            ),
            Paper(
                title="Paper 2",
                abstract="Abstract 2",
                url="https://test2.com",
                doi="10.1234/test2",
                authors="Author",
                source_platform="test",
            ),
        ]

        mock_client = MagicMock(spec=HTTPClient)

        result, applied = await _embedding_rank(
            mock_client, query="", papers=papers, limit=10, settings=settings
        )

        # 应该返回原始顺序
        assert len(result) == 2
        assert applied is False
        assert result[0].title == "Paper 1"


# ============================================================================
# _rerank_rank Tests
# ============================================================================


class TestRerankRank:
    """测试 _rerank_rank 函数"""

    @pytest.mark.asyncio
    async def test_rerank_rank_empty_papers(self) -> None:
        """测试空论文列表"""
        settings = Settings()
        mock_client = MagicMock(spec=HTTPClient)

        result, applied, stats = await _rerank_rank(
            mock_client, query="test", papers=[], limit=10, settings=settings
        )

        assert result == []
        assert applied is False
        assert stats["docs"] == 0

    @pytest.mark.asyncio
    async def test_rerank_rank_no_llm_config(self) -> None:
        """测试无 LLM 配置时回退到简单排序"""
        settings = Settings(llm_base_url="", rerank_model="")

        papers = [
            Paper(
                title="Machine Learning Paper",
                abstract="About ML",
                url="https://test.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="test",
            ),
        ]

        mock_client = MagicMock(spec=HTTPClient)

        result, applied, stats = await _rerank_rank(
            mock_client, query="machine learning", papers=papers, limit=10, settings=settings
        )

        assert len(result) == 1
        assert applied is False
        assert stats["docs"] == 0

    @pytest.mark.asyncio
    async def test_rerank_rank_empty_query(self) -> None:
        """测试空查询"""
        settings = Settings()

        papers = [
            Paper(
                title="Paper 1",
                abstract="Abstract 1",
                url="https://test1.com",
                doi="10.1234/test1",
                authors="Author",
                source_platform="test",
            ),
        ]

        mock_client = MagicMock(spec=HTTPClient)

        result, applied, stats = await _rerank_rank(
            mock_client, query="", papers=papers, limit=10, settings=settings
        )

        assert len(result) == 1
        assert applied is False
        assert stats["docs"] == 0

    @pytest.mark.asyncio
    async def test_rerank_rank_with_abstract(self) -> None:
        """测试计算有意义的摘要统计"""
        # 需要有效的 LLM 配置才能进入统计逻辑
        settings = Settings(llm_base_url="http://test", rerank_model="test-model")

        papers = [
            Paper(
                title="Paper 1",
                abstract="This is a meaningful abstract with content.",
                url="https://test1.com",
                doi="10.1234/test1",
                authors="Author",
                source_platform="test",
            ),
            Paper(
                title="Paper 2",
                abstract="No abstract available",
                url="https://test2.com",
                doi="10.1234/test2",
                authors="Author",
                source_platform="test",
            ),
        ]

        mock_client = MagicMock(spec=HTTPClient)

        # Mock rerank 返回空结果，触发回退到简单排序
        with patch("src.paper_search.search.rerank", return_value=[]):
            result, applied, stats = await _rerank_rank(
                mock_client, query="test", papers=papers, limit=10, settings=settings
            )

        assert len(result) == 2
        assert applied is False  # 回退到简单排序
        # 只有一个有意义的摘要
        assert stats["docs_with_abstract"] == 1
        assert stats["docs"] == 2


# ============================================================================
# _fill_oa_paper_urls Tests
# ============================================================================


class TestFillOaPaperUrls:
    """测试 _fill_oa_paper_urls 函数"""

    @pytest.mark.asyncio
    async def test_fill_oa_empty_papers(self) -> None:
        """测试空论文列表"""
        settings = Settings()
        mock_client = MagicMock(spec=HTTPClient)

        stats = await _fill_oa_paper_urls(mock_client, papers=[], settings=settings)

        assert stats["unpaywall_attempts"] == 0
        assert stats["core_attempts"] == 0

    @pytest.mark.asyncio
    async def test_fill_oa_no_doi(self) -> None:
        """测试无 DOI 的论文"""
        settings = Settings()

        papers = [
            Paper(
                title="Paper",
                abstract="Abstract",
                url="https://test.com",
                doi="",  # 无 DOI
                authors="Author",
                source_platform="test",
            )
        ]

        mock_client = MagicMock(spec=HTTPClient)

        stats = await _fill_oa_paper_urls(mock_client, papers=papers, settings=settings)

        # 应该尝试 CORE
        assert stats["core_attempts"] == 1
        assert stats["unpaywall_attempts"] == 0

    @pytest.mark.asyncio
    async def test_fill_oa_with_doi(self) -> None:
        """测试有 DOI 的论文"""
        settings = Settings()

        papers = [
            Paper(
                title="Paper",
                abstract="Abstract",
                url="https://test.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="test",
            )
        ]

        mock_client = MagicMock(spec=HTTPClient)

        stats = await _fill_oa_paper_urls(mock_client, papers=papers, settings=settings)

        # 应该尝试 Unpaywall
        assert stats["unpaywall_attempts"] == 1

    @pytest.mark.asyncio
    async def test_fill_oa_already_has_url(self) -> None:
        """测试已有 OA URL 的论文"""
        settings = Settings()

        papers = [
            Paper(
                title="Paper",
                abstract="Abstract",
                url="https://test.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="test",
                oa_paper_url="https://existing.com/paper.pdf",  # 已有 URL
            )
        ]

        mock_client = MagicMock(spec=HTTPClient)

        stats = await _fill_oa_paper_urls(mock_client, papers=papers, settings=settings)

        # 应该跳过
        assert stats["unpaywall_attempts"] == 0
        assert stats["core_attempts"] == 0

    @pytest.mark.asyncio
    async def test_fill_oa_concurrency_limit(self) -> None:
        """测试并发限制"""
        settings = Settings(oa_max_concurrency=2)

        papers = [
            Paper(
                title=f"Paper {i}",
                abstract="Abstract",
                url=f"https://test{i}.com",
                doi=f"10.1234/test.{i}",
                authors="Author",
                source_platform="test",
            )
            for i in range(5)
        ]

        mock_client = MagicMock(spec=HTTPClient)

        # Mock unpaywall 返回 None（没有找到 URL）
        with patch("src.paper_search.search.unpaywall_find_pdf_url", return_value=None):
            stats = await _fill_oa_paper_urls(mock_client, papers=papers, settings=settings)

        # 应该尝试所有 5 个论文
        assert stats["unpaywall_attempts"] == 5


# ============================================================================
# _fill_agent_remarks Tests
# ============================================================================


class TestFillAgentRemarks:
    """测试 _fill_agent_remarks 函数"""

    @pytest.mark.asyncio
    async def test_fill_agent_remarks_empty_papers(self) -> None:
        """测试空论文列表"""
        settings = Settings(summary_enabled=False)
        mock_client = MagicMock(spec=HTTPClient)

        result = await _fill_agent_remarks(mock_client, query="test", papers=[], settings=settings)

        # 函数返回 None，修改 papers in-place
        assert result is None

    @pytest.mark.asyncio
    async def test_fill_agent_remarks_disabled(self) -> None:
        """测试禁用摘要生成"""
        settings = Settings(summary_enabled=False)

        papers = [
            Paper(
                title="Paper",
                abstract="Abstract",
                url="https://test.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="test",
            )
        ]

        mock_client = MagicMock(spec=HTTPClient)

        result = await _fill_agent_remarks(mock_client, query="test", papers=papers, settings=settings)

        # 函数返回 None，且将 agent_remark 设置为空字符串
        assert result is None
        assert papers[0].agent_remark == ""

    @pytest.mark.asyncio
    async def test_fill_agent_remarks_no_llm_config(self) -> None:
        """测试无 LLM 配置"""
        settings = Settings(summary_enabled=True, llm_base_url="", summary_model="")

        papers = [
            Paper(
                title="Paper",
                abstract="Abstract",
                url="https://test.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="test",
            )
        ]

        mock_client = MagicMock(spec=HTTPClient)

        result = await _fill_agent_remarks(mock_client, query="test", papers=papers, settings=settings)

        # 函数返回 None
        assert result is None

    @pytest.mark.asyncio
    async def test_fill_agent_remarks_limit(self) -> None:
        """测试论文数量限制"""
        settings = Settings(
            summary_enabled=True,
            llm_base_url="http://test",
            summary_model="test-model",
            summary_max_papers=3,
        )

        papers = [
            Paper(
                title=f"Paper {i}",
                abstract="Abstract",
                url=f"https://test{i}.com",
                doi=f"10.1234/test.{i}",
                authors="Author",
                source_platform="test",
            )
            for i in range(10)
        ]

        mock_client = MagicMock(spec=HTTPClient)

        # Mock generate_agent_remarks_batch 返回空
        with patch("src.paper_search.search.generate_agent_remarks_batch", return_value=[]):
            result = await _fill_agent_remarks(mock_client, query="test", papers=papers, settings=settings)

        # 函数返回 None
        assert result is None

    @pytest.mark.asyncio
    async def test_fill_agent_remarks_success(self) -> None:
        """测试成功生成摘要"""
        settings = Settings(
            summary_enabled=True,
            llm_base_url="http://test",
            llm_api_key="test-key",  # 需要 API key 才能进入 LLM 逻辑
            summary_model="test-model",
            summary_max_papers=10,
            summary_batch_size=1,  # 使用批处理为1以简化测试
        )

        papers = [
            Paper(
                title="Paper 1",
                abstract="Abstract 1",
                url="https://test1.com",
                doi="10.1234/test1",
                authors="Author",
                source_platform="test",
            ),
            Paper(
                title="Paper 2",
                abstract="Abstract 2",
                url="https://test2.com",
                doi="10.1234/test2",
                authors="Author",
                source_platform="test",
            ),
        ]

        mock_client = MagicMock(spec=HTTPClient)

        # Mock generate_agent_remark (单个摘要生成)
        async def mock_generate_remark(client, cfg, model, query, paper, max_abstract_chars):
            return f"Summary for {paper.title}"

        with patch("src.paper_search.search.generate_agent_remark", side_effect=mock_generate_remark):
            result = await _fill_agent_remarks(mock_client, query="test", papers=papers, settings=settings)

        # 函数返回 None，papers 被修改
        assert result is None
        # 验证至少有一个论文有摘要
        assert any(p.agent_remark for p in papers)
