"""测试 src/paper_search/search.py 模块"""
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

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
from src.paper_search.models import Paper
from src.common.http_client import HTTPClient


# ============================================================================
# _looks_like_snippet Tests
# ============================================================================


class TestLooksLikeSnippet:
    """_looks_like_snippet 函数测试"""

    def test_looks_like_snippet_with_ellipsis(self) -> None:
        """测试包含省略号的文本"""
        assert _looks_like_snippet("This is a snippet... with more text")
        assert _looks_like_snippet("This is a snippet… with more text")

    def test_looks_like_snippet_trailing_ellipsis(self) -> None:
        """测试以省略号结尾"""
        assert _looks_like_snippet("This is a snippet...")
        assert _looks_like_snippet("This is a snippet…")

    def test_looks_like_snippet_normal(self) -> None:
        """测试正常文本"""
        assert not _looks_like_snippet("This is a normal abstract.")

    def test_looks_like_snippet_empty(self) -> None:
        """测试空文本"""
        assert not _looks_like_snippet("")

    def test_looks_like_snippet_whitespace_only(self) -> None:
        """测试仅空格"""
        assert not _looks_like_snippet("   ")


# ============================================================================
# _extract_doi_from_text Tests
# ============================================================================


class TestExtractDoiFromText:
    """_extract_doi_from_text 函数测试"""

    def test_extract_doi_valid(self) -> None:
        """测试有效 DOI"""
        text = "See the paper at https://doi.org/10.1234/example.1234"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/example.1234"

    def test_extract_doi_with_punctuation(self) -> None:
        """测试带标点的 DOI"""
        text = "The DOI is 10.1234/test.5678, and more text."
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test.5678"

    def test_extract_doi_with_parentheses(self) -> None:
        """测试带括号的 DOI"""
        text = "(DOI: 10.1234/test.1234)"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test.1234"

    def test_extract_doi_none(self) -> None:
        """测试无 DOI"""
        text = "This text has no DOI in it"
        result = _extract_doi_from_text(text)
        assert result == ""

    def test_extract_doi_empty(self) -> None:
        """测试空字符串"""
        result = _extract_doi_from_text("")
        assert result == ""

    def test_extract_doi_short_prefix(self) -> None:
        """测试标准 DOI 格式 (需要至少 4 位数字)"""
        text = "DOI 10.1234/test"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test"


# ============================================================================
# _merge_into Tests
# ============================================================================


class TestMergeInto:
    """_merge_into 函数测试"""

    def test_merge_into_abstract(self) -> None:
        """测试合并摘要 - 从空摘要开始"""
        primary = Paper(
            title="Test",
            abstract="",  # Empty - should always be replaced
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        incoming = Paper(
            title="Test",
            abstract="Much longer and more detailed abstract",
            url="https://other.com",
            doi="10.5678/other",
            authors="Other",
            source_platform="Other",
        )
        _merge_into(primary, incoming)
        assert primary.abstract == "Much longer and more detailed abstract"

    def test_merge_into_google_scholar_snippet(self) -> None:
        """测试合并 Google Scholar snippet"""
        primary = Paper(
            title="Test",
            abstract="Short snippet...",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="GoogleScholar",
        )
        incoming = Paper(
            title="Test",
            abstract="Full detailed abstract",
            url="https://other.com",
            doi="10.5678/other",
            authors="Other",
            source_platform="Other",
        )
        _merge_into(primary, incoming)
        assert primary.abstract == "Full detailed abstract"

    def test_merge_into_url(self) -> None:
        """测试合并 URL"""
        primary = Paper(
            title="Test",
            abstract="Abstract",
            url="",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        incoming = Paper(
            title="Test",
            abstract="Other",
            url="https://other.com",
            doi="10.5678/other",
            authors="Other",
            source_platform="Other",
        )
        _merge_into(primary, incoming)
        assert primary.url == "https://other.com"

    def test_merge_into_doi(self) -> None:
        """测试合并 DOI"""
        primary = Paper(
            title="Test",
            abstract="Abstract",
            url="https://example.com",
            doi="",
            authors="Author",
            source_platform="Test",
        )
        incoming = Paper(
            title="Test",
            abstract="Other",
            url="https://other.com",
            doi="10.5678/other",
            authors="Other",
            source_platform="Other",
        )
        _merge_into(primary, incoming)
        assert primary.doi == "10.5678/other"

    def test_merge_into_authors(self) -> None:
        """测试合并作者"""
        primary = Paper(
            title="Test",
            abstract="Abstract",
            url="https://example.com",
            doi="10.1234/test",
            authors="",
            source_platform="Test",
        )
        incoming = Paper(
            title="Test",
            abstract="Other",
            url="https://other.com",
            doi="10.5678/other",
            authors="New Author",
            source_platform="Other",
        )
        _merge_into(primary, incoming)
        assert primary.authors == "New Author"

    def test_merge_into_oa_paper_url(self) -> None:
        """测试合并开放获取 URL"""
        primary = Paper(
            title="Test",
            abstract="Abstract",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
            oa_paper_url="",
        )
        incoming = Paper(
            title="Test",
            abstract="Other",
            url="https://other.com",
            doi="10.5678/other",
            authors="Other",
            source_platform="Other",
            oa_paper_url="https://openaccess.com/paper.pdf",
        )
        _merge_into(primary, incoming)
        assert primary.oa_paper_url == "https://openaccess.com/paper.pdf"

    def test_merge_into_no_override(self) -> None:
        """测试不覆盖已有值"""
        primary = Paper(
            title="Test",
            abstract="Primary abstract",
            url="https://primary.com",
            doi="10.1234/primary",
            authors="Primary Author",
            source_platform="Test",
        )
        incoming = Paper(
            title="Test",
            abstract="Incoming abstract",
            url="https://incoming.com",
            doi="10.5678/incoming",
            authors="Incoming Author",
            source_platform="Other",
        )
        _merge_into(primary, incoming)
        assert primary.abstract == "Primary abstract"
        assert primary.url == "https://primary.com"
        assert primary.doi == "10.1234/primary"
        assert primary.authors == "Primary Author"


# ============================================================================
# _dedupe_keep_first Tests
# ============================================================================


class TestDedupeKeepFirst:
    """_dedupe_keep_first 函数测试"""

    def test_dedupe_keep_first_no_duplicates(self) -> None:
        """测试无重复"""
        papers = [
            Paper(
                title=f"Paper {i}",
                abstract=f"Abstract {i}",
                url=f"https://example.com/{i}",
                doi=f"10.1234/test.{i}",
                authors=f"Author {i}",
                source_platform="Test",
            )
            for i in range(3)
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 3

    def test_dedupe_keep_first_by_doi(self) -> None:
        """测试按 DOI 去重"""
        papers = [
            Paper(
                title="Paper 1",
                abstract="Abstract 1",
                url="https://example.com/1",
                doi="10.1234/test",
                authors="Author 1",
                source_platform="Test1",
            ),
            Paper(
                title="Paper 2",
                abstract="Abstract 2",
                url="https://example.com/2",
                doi="10.1234/test",
                authors="Author 2",
                source_platform="Test2",
            ),
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 1
        assert result[0].title == "Paper 1"
        assert result[0].source_platform == "Test1"

    def test_dedupe_keep_first_by_title(self) -> None:
        """测试按标题去重"""
        papers = [
            Paper(
                title="Same Title",
                abstract="Abstract 1",
                url="https://example.com/1",
                doi="10.1234/test1",
                authors="Author 1",
                source_platform="Test1",
            ),
            Paper(
                title="Same Title",
                abstract="Abstract 2",
                url="https://example.com/2",
                doi="10.1234/test2",
                authors="Author 2",
                source_platform="Test2",
            ),
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 1
        assert result[0].doi == "10.1234/test1"

    def test_dedupe_keep_first_upgrade_doi(self) -> None:
        """测试无 DOI 的记录被有 DOI 的记录升级"""
        papers = [
            Paper(
                title="Same Title",
                abstract="Abstract 1",
                url="https://example.com/1",
                doi="",
                authors="Author 1",
                source_platform="Test1",
            ),
            Paper(
                title="Same Title",
                abstract="Abstract 2",
                url="https://example.com/2",
                doi="10.1234/test",
                authors="Author 2",
                source_platform="Test2",
            ),
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 1
        assert result[0].doi == "10.1234/test"

    def test_dedupe_keep_first_preserves_order(self) -> None:
        """测试保持顺序"""
        papers = [
            Paper(
                title=f"Paper {i}",
                abstract=f"Abstract {i}",
                url=f"https://example.com/{i}",
                doi=f"10.1234/test.{i}",
                authors=f"Author {i}",
                source_platform="Test",
            )
            for i in range(5)
        ]
        result = _dedupe_keep_first(papers)
        assert [p.title for p in result] == [f"Paper {i}" for i in range(5)]

    def test_deduke_normalizes_fields(self) -> None:
        """测试字段规范化"""
        papers = [
            Paper(
                title="  Paper Title  ",
                abstract="  Abstract  ",
                url="  https://example.com  ",
                doi=" 10.1234/test ",
                authors="  Author  ",
                source_platform="Test",
            ),
        ]
        result = _dedupe_keep_first(papers)
        assert result[0].title == "Paper Title"
        assert result[0].abstract == "Abstract"
        assert result[0].url == "https://example.com"
        assert result[0].doi == "10.1234/test"
        assert result[0].authors == "Author"


# ============================================================================
# _simple_rank Tests
# ============================================================================


class TestSimpleRank:
    """_simple_rank 函数测试"""

    def test_simple_rank_basic(self) -> None:
        """测试基本排序"""
        papers = [
            Paper(
                title="Machine Learning Basics",
                abstract="Introduction to ML",
                url="https://example.com/1",
                doi="10.1234/test1",
                authors="Author 1",
                source_platform="Test",
            ),
            Paper(
                title="Deep Learning Advanced",
                abstract="About neural networks",
                url="https://example.com/2",
                doi="10.1234/test2",
                authors="Author 2",
                source_platform="Test",
            ),
            Paper(
                title="Machine Learning Applications",
                abstract="ML in practice",
                url="https://example.com/3",
                doi="10.1234/test3",
                authors="Author 3",
                source_platform="Test",
            ),
        ]
        result = _simple_rank("machine learning", papers, limit=10)
        # "machine learning" appears in title of papers 0 and 2
        # Paper 0: "Machine Learning Basics" - 2 matches in title
        # Paper 2: "Machine Learning Applications" - 2 matches in title
        # Paper 1: no matches in title, 1 in abstract
        assert result[0].title == "Machine Learning Basics"
        assert result[1].title == "Machine Learning Applications"

    def test_simple_rank_empty_query(self) -> None:
        """测试空查询"""
        papers = [
            Paper(
                title="Test",
                abstract="Abstract",
                url="https://example.com",
                doi="10.1234/test",
                authors="Author",
                source_platform="Test",
            )
        ]
        result = _simple_rank("", papers, limit=5)
        assert len(result) == 1

    def test_simple_rank_limit(self) -> None:
        """测试限制数量"""
        papers = [
            Paper(
                title=f"Paper {i}",
                abstract=f"Abstract {i}",
                url=f"https://example.com/{i}",
                doi=f"10.1234/test.{i}",
                authors=f"Author {i}",
                source_platform="Test",
            )
            for i in range(10)
        ]
        result = _simple_rank("query", papers, limit=3)
        assert len(result) == 3


# ============================================================================
# _paper_text_for_embedding Tests
# ============================================================================


class TestPaperTextForEmbedding:
    """_paper_text_for_embedding 函数测试"""

    def test_paper_text_for_embedding_full(self) -> None:
        """测试完整论文文本"""
        paper = Paper(
            title="Test Paper",
            abstract="This is a test abstract",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_embedding(paper)
        assert "Title: Test Paper" in result
        assert "Abstract: This is a test abstract" in result

    def test_paper_text_for_embedding_truncates_abstract(self) -> None:
        """测试摘要截断"""
        long_abstract = "x" * 5000
        paper = Paper(
            title="Test",
            abstract=long_abstract,
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_embedding(paper, max_abstract_chars=1000)
        assert len(result) < 1100  # Account for "Title: " and "Abstract: " prefixes

    def test_paper_text_for_embedding_title_only(self) -> None:
        """测试仅标题"""
        paper = Paper(
            title="Test Paper",
            abstract="",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_embedding(paper)
        assert "Title: Test Paper" in result
        assert "Abstract:" not in result

    def test_paper_text_for_embedding_empty(self) -> None:
        """测试空论文"""
        paper = Paper(
            title="",
            abstract="",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_embedding(paper)
        assert result == "(empty paper)"


# ============================================================================
# _is_meaningful_abstract Tests
# ============================================================================


class TestIsMeaningfulAbstract:
    """_is_meaningful_abstract 函数测试"""

    def test_is_meaningful_abstract_valid(self) -> None:
        """测试有效摘要"""
        assert _is_meaningful_abstract("This is a valid abstract with content.")

    def test_is_meaningful_abstract_no_abstract_available(self) -> None:
        """测试 'no abstract available'"""
        assert not _is_meaningful_abstract("No abstract available")

    def test_is_meaningful_abstract_abstract_not_available(self) -> None:
        """测试 'abstract not available'"""
        assert not _is_meaningful_abstract("Abstract not available")

    def test_is_meaningful_abstract_na_variants(self) -> None:
        """测试 N/A 变体"""
        assert not _is_meaningful_abstract("N/A")
        assert not _is_meaningful_abstract("n/a")
        assert not _is_meaningful_abstract("NA")
        assert not _is_meaningful_abstract("na")
        assert not _is_meaningful_abstract("None")

    def test_is_meaningful_abstract_chinese(self) -> None:
        """测试中文无摘要"""
        assert not _is_meaningful_abstract("暂无摘要")

    def test_is_meaningful_abstract_empty(self) -> None:
        """测试空字符串"""
        assert not _is_meaningful_abstract("")
        assert not _is_meaningful_abstract("   ")


# ============================================================================
# _cosine_similarity Tests
# ============================================================================


class TestCosineSimilarity:
    """_cosine_similarity 函数测试"""

    def test_cosine_similarity_identical(self) -> None:
        """测试相同向量"""
        a = [1.0, 2.0, 3.0]
        b = [1.0, 2.0, 3.0]
        result = _cosine_similarity(a, b)
        assert result == pytest.approx(1.0)

    def test_cosine_similarity_orthogonal(self) -> None:
        """测试正交向量"""
        a = [1.0, 0.0, 0.0]
        b = [0.0, 1.0, 0.0]
        result = _cosine_similarity(a, b)
        assert result == pytest.approx(0.0)

    def test_cosine_similarity_opposite(self) -> None:
        """测试相反向量"""
        a = [1.0, 1.0, 1.0]
        b = [-1.0, -1.0, -1.0]
        result = _cosine_similarity(a, b)
        assert result == pytest.approx(-1.0)

    def test_cosine_similarity_different_lengths(self) -> None:
        """测试不同长度向量"""
        a = [1.0, 2.0, 3.0]
        b = [1.0, 2.0]
        result = _cosine_similarity(a, b)
        # Uses zip with strict=False, so compares first 2 elements
        assert 0 < result <= 1.0

    def test_cosine_similarity_zero_vector(self) -> None:
        """测试零向量"""
        a = [0.0, 0.0, 0.0]
        b = [1.0, 2.0, 3.0]
        result = _cosine_similarity(a, b)
        assert result == 0.0

    def test_cosine_similarity_partial_match(self) -> None:
        """测试部分匹配"""
        a = [1.0, 2.0, 3.0]
        b = [2.0, 4.0, 5.0]
        result = _cosine_similarity(a, b)
        assert 0.9 < result < 1.0


# ============================================================================
# _paper_text_for_rerank Tests
# ============================================================================


class TestPaperTextForRerank:
    """_paper_text_for_rerank 函数测试"""

    def test_paper_text_for_rerank_full(self) -> None:
        """测试完整论文文本"""
        paper = Paper(
            title="Test Paper",
            abstract="This is a meaningful abstract.",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_rerank(paper, max_chars=1000)
        assert "Title: Test Paper" in result
        assert "Abstract: This is a meaningful abstract." in result

    def test_paper_text_for_rerank_skips_placeholder_abstract(self) -> None:
        """测试跳过占位符摘要"""
        paper = Paper(
            title="Test Paper",
            abstract="No abstract available",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_rerank(paper, max_chars=1000)
        assert "Title: Test Paper" in result
        assert "Abstract:" not in result

    def test_paper_text_for_rerank_truncates(self) -> None:
        """测试截断"""
        paper = Paper(
            title="Test Paper",
            abstract="x" * 5000,
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_rerank(paper, max_chars=200)
        assert len(result) <= 200

    def test_paper_text_for_rerank_empty(self) -> None:
        """测试空论文"""
        paper = Paper(
            title="",
            abstract="",
            url="https://example.com",
            doi="10.1234/test",
            authors="Author",
            source_platform="Test",
        )
        result = _paper_text_for_rerank(paper, max_chars=1000)
        assert result == "(empty paper)"
