"""测试 paper_search/search.py 模块的辅助函数"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.paper_search.config import Settings
from src.paper_search.http_client import HTTPClient
from src.paper_search.models import Paper
from src.paper_search.search import (
    _looks_like_snippet,
    _extract_doi_from_text,
    _merge_into,
    _dedupe_keep_first,
    _simple_rank,
    _paper_text_for_embedding,
    _is_meaningful_abstract,
    _cosine_similarity,
    _paper_text_for_rerank,
)


# ============================================================================
# 辅助函数测试
# ============================================================================


class TestHelperFunctions:
    """测试 search.py 的辅助函数"""

    def test_looks_like_snippet_with_ellipsis(self) -> None:
        """测试带省略号的文本"""
        assert _looks_like_snippet("This is a snippet...")
        assert _looks_like_snippet("This is a snippet...")
        assert _looks_like_snippet("Text with ... in middle")
        assert not _looks_like_snippet("Complete text without ellipsis")
        assert not _looks_like_snippet("")
        assert not _looks_like_snippet("   ")

    def test_looks_like_snippet_ending_with_ellipsis(self) -> None:
        """测试以省略号结尾的文本"""
        assert _looks_like_snippet("Ends with...")
        assert _looks_like_snippet("Ends with...")
        assert not _looks_like_snippet("Ends with normal.")

    def test_extract_doi_from_text_valid(self) -> None:
        """测试提取有效 DOI"""
        assert _extract_doi_from_text("DOI: 10.1234/test.5678") == "10.1234/test.5678"
        assert _extract_doi_from_text("See 10.1000/xyz.123 for details") == "10.1000/xyz.123"

    def test_extract_doi_from_text_with_punctuation(self) -> None:
        """测试带标点符号的 DOI 提取"""
        text = "The paper (10.1234/test.5678) shows..."
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test.5678"

    def test_extract_doi_from_text_no_doi(self) -> None:
        """测试无 DOI 的文本"""
        assert _extract_doi_from_text("No DOI here") == ""
        assert _extract_doi_from_text("") == ""
        assert _extract_doi_from_text("10.123/short") == ""  # 至少需要 4 位数字

    def test_merge_into_updates_abstract(self) -> None:
        """测试合并摘要"""
        primary = Paper(title="Primary", abstract="Short", url="", doi="", authors="", source_platform="GoogleScholar")
        incoming = Paper(title="Primary", abstract="Much longer abstract text here", url="", doi="", authors="", source_platform="Test")

        _merge_into(primary, incoming)
        assert primary.abstract == "Much longer abstract text here"

    def test_merge_into_preserves_better_abstract(self) -> None:
        """测试保留更好的摘要"""
        primary = Paper(title="Primary", abstract="Long detailed abstract", url="", doi="", authors="", source_platform="Test")
        incoming = Paper(title="Primary", abstract="Short", url="", doi="", authors="", source_platform="Test")

        _merge_into(primary, incoming)
        assert primary.abstract == "Long detailed abstract"

    def test_merge_into_updates_missing_fields(self) -> None:
        """测试更新缺失字段"""
        primary = Paper(title="Primary", abstract="", url="", doi="", authors="", source_platform="Test")
        incoming = Paper(title="Primary", abstract="New abstract", url="https://example.com", doi="10.1234/test", authors="", source_platform="Test")

        _merge_into(primary, incoming)
        assert primary.abstract == "New abstract"
        assert primary.url == "https://example.com"
        assert primary.doi == "10.1234/test"

    def test_merge_into_updates_oa_url(self) -> None:
        """测试更新 OA URL"""
        primary = Paper(title="Primary", abstract="", url="", doi="", authors="", source_platform="Test")
        primary.oa_paper_url = ""
        incoming = Paper(title="Primary", abstract="", url="", doi="", authors="", source_platform="Test")
        incoming.oa_paper_url = "https://example.com/open.pdf"

        _merge_into(primary, incoming)
        assert primary.oa_paper_url == "https://example.com/open.pdf"

    def test_dedupe_by_doi(self) -> None:
        """测试按 DOI 去重"""
        papers = [
            Paper(title="Paper 1", abstract="", url="", doi="10.1234/test", authors="", source_platform="A"),
            Paper(title="Paper 2", abstract="", url="", doi="10.1234/test", authors="", source_platform="B"),
            Paper(title="Paper 3", abstract="", url="", doi="10.5678/other", authors="", source_platform="A"),
        ]

        result = _dedupe_keep_first(papers)
        assert len(result) == 2
        assert result[0].title == "Paper 1"
        assert result[1].title == "Paper 3"

    def test_dedupe_by_title(self) -> None:
        """测试按标题去重"""
        papers = [
            Paper(title="  Same Title  ", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Same Title", abstract="", url="", doi="", authors="", source_platform="B"),
            Paper(title="Different Title", abstract="", url="", doi="", authors="", source_platform="A"),
        ]

        result = _dedupe_keep_first(papers)
        assert len(result) == 2
        assert result[0].title == "Same Title"
        assert result[1].title == "Different Title"

    def test_dedupe_upgrades_with_doi(self) -> None:
        """测试用 DOI 升级现有条目"""
        papers = [
            Paper(title="Same Title", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Same Title", abstract="", url="", doi="10.1234/test", authors="", source_platform="B"),
        ]

        result = _dedupe_keep_first(papers)
        assert len(result) == 1
        assert result[0].doi == "10.1234/test"

    def test_simple_rank_basic(self) -> None:
        """测试基本排序"""
        papers = [
            Paper(title="machine learning methods", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="unrelated title", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="machine learning paper", abstract="with details", url="", doi="", authors="", source_platform="A"),
        ]

        result = _simple_rank("machine learning", papers, limit=10)
        # 前 2 个应该包含 "machine" 在标题中
        assert "machine" in result[0].title.lower()
        assert "machine" in result[1].title.lower()
        assert result[2].title == "unrelated title"

    def test_simple_rank_respects_limit(self) -> None:
        """测试排序限制"""
        papers = [
            Paper(title=f"Paper {i}", abstract="", url="", doi="", authors="", source_platform="A")
            for i in range(10)
        ]

        result = _simple_rank("test", papers, limit=5)
        assert len(result) == 5

    def test_simple_rank_empty_query(self) -> None:
        """测试空查询"""
        papers = [
            Paper(title="Paper 1", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Paper 2", abstract="", url="", doi="", authors="", source_platform="A"),
        ]

        result = _simple_rank("", papers, limit=10)
        assert len(result) == 2

    def test_paper_text_for_embedding(self) -> None:
        """测试生成嵌入文本"""
        paper = Paper(
            title="Test Title",
            abstract="Test abstract",
            url="",
            doi="",
            authors="",
            source_platform="A"
        )

        text = _paper_text_for_embedding(paper)
        assert "Title: Test Title" in text
        assert "Abstract: Test abstract" in text

    def test_paper_text_for_embedding_empty_paper(self) -> None:
        """测试空论文生成嵌入文本"""
        paper = Paper(title="", abstract="", url="", doi="", authors="", source_platform="A")

        text = _paper_text_for_embedding(paper)
        assert text == "(empty paper)"

    def test_paper_text_for_embedding_max_abstract_chars(self) -> None:
        """测试摘要最大字符限制"""
        long_abstract = "a" * 5000
        paper = Paper(title="Test", abstract=long_abstract, url="", doi="", authors="", source_platform="A")

        text = _paper_text_for_embedding(paper, max_abstract_chars=100)
        assert "Abstract:" in text
        # 摘要应被截断
        assert len(text.split("Abstract: ")[1]) <= 100

    def test_paper_text_for_rerank(self) -> None:
        """测试重排序文本生成"""
        paper = Paper(
            title="Test Title",
            abstract="Meaningful abstract content",
            url="",
            doi="",
            authors="",
            source_platform="A"
        )

        text = _paper_text_for_rerank(paper, max_chars=1000)
        assert "Title: Test Title" in text
        assert "Abstract: Meaningful abstract content" in text

    def test_paper_text_for_rerank_non_meaningful_abstract(self) -> None:
        """测试非有意义摘要的重排序文本"""
        paper = Paper(
            title="Test Title",
            abstract="No abstract available",
            url="",
            doi="",
            authors="",
            source_platform="A"
        )

        text = _paper_text_for_rerank(paper, max_chars=1000)
        assert "Title: Test Title" in text
        assert "Abstract:" not in text  # 不应包含无意义的摘要

    def test_paper_text_for_rerank_max_chars(self) -> None:
        """测试重排序文本最大字符限制"""
        paper = Paper(
            title="A" * 100,
            abstract="B" * 500,
            url="",
            doi="",
            authors="",
            source_platform="A"
        )

        text = _paper_text_for_rerank(paper, max_chars=200)
        assert len(text) <= 200

    def test_paper_text_for_rerank_empty_paper(self) -> None:
        """测试空论文重排序文本"""
        paper = Paper(title="", abstract="", url="", doi="", authors="", source_platform="A")

        text = _paper_text_for_rerank(paper, max_chars=1000)
        assert text == "(empty paper)"

    def test_simple_rank_with_abstract_hits(self) -> None:
        """测试包含摘要匹配的排序"""
        papers = [
            Paper(title="title", abstract="machine learning content", url="", doi="", authors="", source_platform="A"),
            Paper(title="machine learning", abstract="irrelevant", url="", doi="", authors="", source_platform="A"),
        ]

        result = _simple_rank("machine learning", papers, limit=10)
        # 标题匹配权重更高，所以第二个应该排在前面
        assert result[0].title == "machine learning"
        assert result[1].title == "title"

    def test_simple_rank_stable_sort(self) -> None:
        """测试排序稳定性"""
        papers = [
            Paper(title="same", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="same", abstract="", url="", doi="", authors="", source_platform="B"),
            Paper(title="same", abstract="", url="", doi="", authors="", source_platform="C"),
        ]

        result = _simple_rank("same", papers, limit=10)
        # 所有分数相同，应保持原始顺序
        assert len(result) == 3
        assert result[0].source_platform == "A"
        assert result[1].source_platform == "B"
        assert result[2].source_platform == "C"

    def test_dedupe_normalizes_fields(self) -> None:
        """测试去重时字段规范化"""
        papers = [
            Paper(title="  Test Title  ", abstract="  Test  ", url="", doi="", authors="", source_platform="A"),
        ]

        result = _dedupe_keep_first(papers)
        assert result[0].title == "Test Title"
        assert result[0].abstract == "Test"

    def test_dedupe_preserves_order(self) -> None:
        """测试去重保持顺序"""
        papers = [
            Paper(title="Paper A", abstract="", url="", doi="10.1/a", authors="", source_platform="A"),
            Paper(title="Paper B", abstract="", url="", doi="10.2/b", authors="", source_platform="A"),
            Paper(title="Paper C", abstract="", url="", doi="10.3/c", authors="", source_platform="A"),
        ]

        result = _dedupe_keep_first(papers)
        assert [p.title for p in result] == ["Paper A", "Paper B", "Paper C"]

    def test_merge_updates_authors(self) -> None:
        """测试合并作者信息"""
        primary = Paper(title="Test", abstract="", url="", doi="", authors="", source_platform="A")
        incoming = Paper(title="Test", abstract="", url="", doi="", authors="Author One; Author Two", source_platform="B")

        _merge_into(primary, incoming)
        assert primary.authors == "Author One; Author Two"

    def test_merge_preserves_url(self) -> None:
        """测试保留现有 URL"""
        primary = Paper(title="Test", abstract="", url="https://existing.com", doi="", authors="", source_platform="A")
        incoming = Paper(title="Test", abstract="", url="https://new.com", doi="", authors="", source_platform="B")

        _merge_into(primary, incoming)
        assert primary.url == "https://existing.com"

    def test_is_meaningful_abstract_valid(self) -> None:
        """测试有效摘要判断"""
        assert _is_meaningful_abstract("This is a meaningful abstract with content.")
        assert _is_meaningful_abstract("Abstract with multiple sentences. More details here.")

    def test_is_meaningful_abstract_placeholder(self) -> None:
        """测试占位符摘要"""
        assert not _is_meaningful_abstract("No abstract available")
        assert not _is_meaningful_abstract("Abstract not available")
        assert not _is_meaningful_abstract("N/A")
        assert not _is_meaningful_abstract("NA")
        assert not _is_meaningful_abstract("none")
        assert not _is_meaningful_abstract("暂无摘要")

    def test_is_meaningful_abstract_empty(self) -> None:
        """测试空摘要"""
        assert not _is_meaningful_abstract("")
        assert not _is_meaningful_abstract("   ")

    def test_cosine_similarity(self) -> None:
        """测试余弦相似度"""
        a = [1.0, 2.0, 3.0]
        b = [1.0, 2.0, 3.0]
        result = _cosine_similarity(a, b)
        assert result == pytest.approx(1.0)

    def test_cosine_similarity_orthogonal(self) -> None:
        """测试正交向量"""
        a = [1.0, 0.0]
        b = [0.0, 1.0]
        result = _cosine_similarity(a, b)
        assert result == pytest.approx(0.0)

    def test_cosine_similarity_different_lengths(self) -> None:
        """测试不同长度向量"""
        a = [1.0, 2.0, 3.0]
        b = [1.0, 2.0]
        result = _cosine_similarity(a, b)
        # 应该处理不同长度的向量
        assert 0.0 <= result <= 1.0

    def test_cosine_similarity_zero_vector(self) -> None:
        """测试零向量"""
        a = [0.0, 0.0]
        b = [1.0, 2.0]
        result = _cosine_similarity(a, b)
        assert result == 0.0

    def test_paper_text_for_embedding_with_only_title(self) -> None:
        """测试只有标题的论文生成嵌入文本"""
        paper = Paper(title="Test Title", abstract="", url="", doi="", authors="", source_platform="A")
        text = _paper_text_for_embedding(paper)
        assert "Title: Test Title" in text
        assert "Abstract:" not in text

    def test_paper_text_for_embedding_with_only_abstract(self) -> None:
        """测试只有摘要的论文生成嵌入文本"""
        paper = Paper(title="", abstract="Test abstract", url="", doi="", authors="", source_platform="A")
        text = _paper_text_for_embedding(paper)
        assert "Title:" not in text
        assert "Abstract: Test abstract" in text

    def test_paper_text_for_rerank_with_only_title(self) -> None:
        """测试只有标题的论文生成重排序文本"""
        paper = Paper(title="Test Title", abstract="", url="", doi="", authors="", source_platform="A")
        text = _paper_text_for_rerank(paper, max_chars=1000)
        assert "Title: Test Title" in text
        assert "Abstract:" not in text

    def test_simple_rank_abstract_weight(self) -> None:
        """测试摘要匹配权重"""
        papers = [
            Paper(title="no match", abstract="machine learning here", url="", doi="", authors="", source_platform="A"),
            Paper(title="machine", abstract="no match", url="", doi="", authors="", source_platform="A"),
        ]

        result = _simple_rank("machine learning", papers, limit=10)
        # 标题匹配（3倍权重）应该胜出，即使只有 1 个词匹配
        assert result[0].title == "machine"
        assert result[1].title == "no match"
