"""测试 paper_search/search.py 模块的额外边缘情况"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.paper_search.config import Settings
from src.paper_search.http_client import HTTPClient
from src.paper_search.models import Paper
from src.paper_search.search import (
    _simple_rank,
    _paper_text_for_embedding,
    _paper_text_for_rerank,
    _is_meaningful_abstract,
    _cosine_similarity,
    _looks_like_snippet,
    _extract_doi_from_text,
    _merge_into,
    _dedupe_keep_first,
)


class TestSimpleRankEdgeCases:
    """测试 _simple_rank 的边缘情况"""

    def test_simple_rank_exact_query_match_in_title(self) -> None:
        """测试标题完全匹配查询"""
        papers = [
            Paper(title="Machine Learning", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Deep Learning", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("machine learning", papers, limit=10)
        assert result[0].title == "Machine Learning"

    def test_simple_rank_case_insensitive(self) -> None:
        """测试大小写不敏感"""
        papers = [
            Paper(title="Machine Learning", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Other", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("MACHINE LEARNING", papers, limit=10)
        assert result[0].title == "Machine Learning"

    def test_simple_rank_abstract_only_match(self) -> None:
        """测试只在摘要中匹配"""
        papers = [
            Paper(title="No match", abstract="machine learning techniques", url="", doi="", authors="", source_platform="A"),
            Paper(title="Other", abstract="no match", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("machine learning", papers, limit=10)
        assert result[0].title == "No match"

    def test_simple_rank_no_match(self) -> None:
        """测试没有匹配时返回原顺序"""
        papers = [
            Paper(title="Paper A", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Paper B", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Paper C", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("xyz", papers, limit=10)
        assert len(result) == 3
        assert result[0].title == "Paper A"
        assert result[1].title == "Paper B"
        assert result[2].title == "Paper C"

    def test_simple_rank_limit_smaller_than_count(self) -> None:
        """测试 limit 小于论文数量"""
        papers = [
            Paper(title=f"Paper {i}", abstract="", url="", doi="", authors="", source_platform="A")
            for i in range(5)
        ]
        result = _simple_rank("paper", papers, limit=2)
        assert len(result) == 2

    def test_simple_rank_empty_papers(self) -> None:
        """测试空论文列表"""
        result = _simple_rank("test", [], limit=10)
        assert result == []

    def test_simple_rank_zero_limit(self) -> None:
        """测试 limit 为 0"""
        papers = [
            Paper(title="Test", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("test", papers, limit=0)
        assert result == []

    def test_simple_rank_query_with_special_chars(self) -> None:
        """测试带特殊字符的查询"""
        papers = [
            Paper(title="C++ Programming", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Java", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("C++", papers, limit=10)
        assert result[0].title == "C++ Programming"

    def test_simple_rank_unicode_query(self) -> None:
        """测试中文查询"""
        papers = [
            Paper(title="机器学习", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="深度学习", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("机器", papers, limit=10)
        assert result[0].title == "机器学习"

    def test_simple_rank_multi_word_title_match(self) -> None:
        """测试标题多词匹配权重计算"""
        papers = [
            Paper(title="Machine Learning Python", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Machine Learning", abstract="Machine Learning", url="", doi="", authors="", source_platform="A"),
            Paper(title="Machine", abstract="", url="", doi="", authors="", source_platform="A"),
        ]
        result = _simple_rank("machine learning python", papers, limit=10)
        # "Machine Learning Python" matches 2/3 words (67%)
        # "Machine Learning" matches 2/2 words (100%)
        # "Machine" matches 1/2 words (50%)
        assert result[0].title == "Machine Learning" or result[0].title == "Machine Learning Python"


class TestIsMeaningfulAbstract:
    """测试 _is_meaningful_abstract 的边缘情况"""

    def test_chinese_placeholder_zan_wu_zhai_yao(self) -> None:
        """测试中文占位符"""
        assert not _is_meaningful_abstract("暂无摘要")
        assert not _is_meaningful_abstract("  暂无摘要  ")

    def test_english_placeholders(self) -> None:
        """测试英文占位符（casefold 进行大小写不敏感比较）"""
        assert not _is_meaningful_abstract("No abstract available")
        assert not _is_meaningful_abstract("Abstract not available")
        # N/A, n/a, NA, na, None, none 全部被识别为占位符
        # 因为代码使用 casefold() 进行大小写不敏感比较
        assert not _is_meaningful_abstract("N/A")
        assert not _is_meaningful_abstract("n/a")
        assert not _is_meaningful_abstract("NA")
        assert not _is_meaningful_abstract("na")
        assert not _is_meaningful_abstract("None")
        assert not _is_meaningful_abstract("none")

    def test_meaningful_abstract(self) -> None:
        """测试有意义的摘要"""
        assert _is_meaningful_abstract("This is a real abstract about research.")
        assert _is_meaningful_abstract("本论文介绍了...")
        assert _is_meaningful_abstract("Abstract with some content.")

    def test_whitespace_only(self) -> None:
        """测试只有空格"""
        assert not _is_meaningful_abstract("   ")
        assert not _is_meaningful_abstract("\t\n")

    def test_very_short_abstract(self) -> None:
        """测试很短的摘要"""
        assert _is_meaningful_abstract("OK")  # 短但有内容
        assert not _is_meaningful_abstract("")  # 空字符串


class TestPaperTextForEmbedding:
    """测试 _paper_text_for_embedding 的边缘情况"""

    def test_max_abstract_chars_zero(self) -> None:
        """测试 max_abstract_chars 为 0（摘要被截断为空字符串，不包含在结果中）"""
        paper = Paper(
            title="Test Title",
            abstract="This is a long abstract that should be truncated",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_embedding(paper, max_abstract_chars=0)
        # 空字符串被认为是 falsy，所以 Abstract 不会被包含
        assert "Abstract:" not in result
        assert result == "Title: Test Title"

    def test_max_abstract_chars_negative(self) -> None:
        """测试负数 max_abstract_chars（转换为 0）"""
        paper = Paper(
            title="Test Title",
            abstract="Abstract content",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_embedding(paper, max_abstract_chars=-10)
        assert result == "Title: Test Title"

    def test_empty_paper(self) -> None:
        """测试空论文"""
        paper = Paper(title="", abstract="", url="", doi="", authors="", source_platform="A")
        result = _paper_text_for_embedding(paper)
        assert result == "(empty paper)"

    def test_title_only(self) -> None:
        """测试只有标题"""
        paper = Paper(title="Only Title", abstract="", url="", doi="", authors="", source_platform="A")
        result = _paper_text_for_embedding(paper)
        assert result == "Title: Only Title"
        assert "Abstract:" not in result

    def test_abstract_only(self) -> None:
        """测试只有摘要"""
        paper = Paper(title="", abstract="Only abstract", url="", doi="", authors="", source_platform="A")
        result = _paper_text_for_embedding(paper)
        assert result == "Abstract: Only abstract"
        assert "Title:" not in result

    def test_long_abstract_truncation(self) -> None:
        """测试长摘要截断"""
        long_abstract = "A" * 5000
        paper = Paper(
            title="Test",
            abstract=long_abstract,
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_embedding(paper, max_abstract_chars=1000)
        assert "Title: Test" in result
        assert "Abstract:" in result
        # 验证摘要被截断
        abstract_lines = [line for line in result.split("\n") if line.startswith("Abstract:")]
        assert len(abstract_lines) == 1
        assert len(abstract_lines[0]) <= 1100  # "Abstract: " + 1000 chars


class TestPaperTextForRerank:
    """测试 _paper_text_for_rerank 的边缘情况"""

    def test_max_chars_zero(self) -> None:
        """测试 max_chars 为 0（返回完整文本，因为条件是 max_chars > 0）"""
        paper = Paper(
            title="Test Title",
            abstract="Test Abstract",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_rerank(paper, max_chars=0)
        # max_chars 为 0 时不截断，返回完整文本
        assert result == "Title: Test Title\nAbstract: Test Abstract"

    def test_max_chars_smaller_than_title(self) -> None:
        """测试 max_chars 小于标题长度"""
        paper = Paper(
            title="Very Long Title That Exceeds Limit",
            abstract="Abstract",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_rerank(paper, max_chars=10)
        assert len(result) <= 10

    def test_abstract_not_included_if_non_meaningful(self) -> None:
        """测试非有意义的摘要不包含在结果中（使用真正的占位符）"""
        paper = Paper(
            title="Test Title",
            abstract="na",  # 这个会被识别为占位符
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_rerank(paper, max_chars=200)
        assert "Title: Test Title" in result
        assert "Abstract:" not in result

    def test_truncation_happens_at_max_chars(self) -> None:
        """测试截断发生在 max_chars 位置"""
        paper = Paper(
            title="Title",
            abstract="A" * 1000,
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        result = _paper_text_for_rerank(paper, max_chars=100)
        # 长度应该接近但不超过 100 (加上 "Title: " 和 "Abstract: " 前缀)
        assert len(result) <= 120


class TestCosineSimilarity:
    """测试 _cosine_similarity 的边缘情况"""

    def test_empty_vectors(self) -> None:
        """测试空向量"""
        result = _cosine_similarity([], [])
        assert result == 0.0

    def test_single_element_vectors(self) -> None:
        """测试单元素向量"""
        result = _cosine_similarity([1.0], [2.0])
        assert result == 1.0

    def test_negative_values(self) -> None:
        """测试负值向量（使用近似值比较）"""
        result = _cosine_similarity([-1.0, 2.0], [1.0, -2.0])
        # 相似度为负表示方向相反（使用 pytest.approx 处理浮点精度）
        assert result == pytest.approx(-1.0)

    def test_zero_vectors(self) -> None:
        """测试全零向量"""
        result = _cosine_similarity([0.0, 0.0], [1.0, 2.0])
        assert result == 0.0

    def test_identical_vectors(self) -> None:
        """测试相同向量"""
        result = _cosine_similarity([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
        assert result == 1.0


class TestDedupeKeepFirst:
    """测试 _dedupe_keep_first 的边缘情况"""

    def test_empty_list(self) -> None:
        """测试空列表"""
        result = _dedupe_keep_first([])
        assert result == []

    def test_single_paper(self) -> None:
        """测试单篇论文"""
        papers = [
            Paper(title="Test", abstract="", url="", doi="", authors="", source_platform="A")
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 1

    def test_all_duplicates(self) -> None:
        """测试全部重复"""
        papers = [
            Paper(title="Same", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="Same", abstract="", url="", doi="", authors="", source_platform="B"),
            Paper(title="Same", abstract="", url="", doi="", authors="", source_platform="C"),
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 1
        assert result[0].source_platform == "A"

    def test_no_duplicates(self) -> None:
        """测试无重复"""
        papers = [
            Paper(title="A", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="B", abstract="", url="", doi="", authors="", source_platform="B"),
            Paper(title="C", abstract="", url="", doi="", authors="", source_platform="C"),
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 3

    def test_preserves_order(self) -> None:
        """测试保持顺序"""
        papers = [
            Paper(title="A", abstract="", url="", doi="", authors="", source_platform="A"),
            Paper(title="A", abstract="", url="", doi="", authors="", source_platform="B"),
            Paper(title="B", abstract="", url="", doi="", authors="", source_platform="C"),
        ]
        result = _dedupe_keep_first(papers)
        assert len(result) == 2
        assert result[0].source_platform == "A"
        assert result[1].source_platform == "C"


class TestExtractDoiFromText:
    """测试 _extract_doi_from_text 的额外情况"""

    def test_doi_with_punctuation(self) -> None:
        """测试带标点的 DOI"""
        text = "See DOI:10.1234/test.5678 for details."
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test.5678"

    def test_multiple_dois_returns_first(self) -> None:
        """测试多个 DOI 返回第一个"""
        text = "Paper 1 DOI:10.1234/test and Paper 2 DOI:10.5678/test"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test"

    def test_doi_at_start_of_text(self) -> None:
        """测试 DOI 在文本开头"""
        text = "10.1234/test.5678 is the DOI"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test.5678"

    def test_doi_with_url(self) -> None:
        """测试 DOI 后跟 URL"""
        text = "DOI 10.1234/test https://example.com"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test"

    def test_invalid_doi_too_short(self) -> None:
        """测试无效的 DOI（太短）"""
        text = "10.1/a"
        result = _extract_doi_from_text(text)
        assert result == ""

    def test_doi_with_parentheses(self) -> None:
        """测试带括号的 DOI"""
        text = "(10.1234/test.5678)"
        result = _extract_doi_from_text(text)
        assert result == "10.1234/test.5678"


class TestLooksLikeSnippet:
    """测试 _looks_like_snippet 的额外情况"""

    def test_multiple_ellipsis(self) -> None:
        """测试多个省略号"""
        assert _looks_like_snippet("Text... more... end")

    def test_ellipsis_in_middle(self) -> None:
        """测试中间的省略号"""
        assert _looks_like_snippet("Start...end")

    def test_ellipsis_at_end(self) -> None:
        """测试结尾的省略号"""
        assert _looks_like_snippet("Some text...")

    def test_no_ellipsis(self) -> None:
        """测试无省略号"""
        assert not _looks_like_snippet("Complete text")
        assert not _looks_like_snippet("Text with. but not ellipsis")

    def test_only_dots(self) -> None:
        """测试只有点（"..." 被识别为片段）"""
        # 根据实际实现，"..." 包含 "..." 所以会被识别为片段
        assert _looks_like_snippet("...")
        assert not _looks_like_snippet(".")

    def test_ellipsis_with_spaces(self) -> None:
        """测试省略号带空格"""
        assert _looks_like_snippet("Text ... end")
        assert _looks_like_snippet("Text...  end")


class TestMergeInto:
    """测试 _merge_into 的额外情况"""

    def test_merge_keeps_primary_oa_url_if_incoming_empty(self) -> None:
        """测试保留主要的 OA URL（incoming 为空）"""
        primary = Paper(
            title="Test",
            abstract="",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        primary.oa_paper_url = "https://example.com/paper.pdf"
        incoming = Paper(
            title="Test",
            abstract="",
            url="",
            doi="",
            authors="",
            source_platform="B",
        )

        _merge_into(primary, incoming)
        assert primary.oa_paper_url == "https://example.com/paper.pdf"

    def test_merge_doesnt_overwrite_better_abstract(self) -> None:
        """测试不覆盖更好的摘要"""
        primary = Paper(
            title="Test",
            abstract="Long and detailed abstract with lots of information",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        incoming = Paper(
            title="Test",
            abstract="Short",
            url="",
            doi="",
            authors="",
            source_platform="B",
        )

        _merge_into(primary, incoming)
        assert primary.abstract == "Long and detailed abstract with lots of information"

    def test_merge_updates_empty_primary_abstract(self) -> None:
        """测试更新空的 primary 摘要"""
        primary = Paper(
            title="Test",
            abstract="",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        incoming = Paper(
            title="Test",
            abstract="New abstract",
            url="",
            doi="",
            authors="",
            source_platform="B",
        )

        _merge_into(primary, incoming)
        assert primary.abstract == "New abstract"

    def test_merge_updates_empty_primary_doi(self) -> None:
        """测试更新空的 primary DOI"""
        primary = Paper(
            title="Test",
            abstract="Abstract",
            url="",
            doi="",
            authors="",
            source_platform="A",
        )
        incoming = Paper(
            title="Test",
            abstract="Abstract",
            url="",
            doi="10.1234/test",
            authors="",
            source_platform="B",
        )

        _merge_into(primary, incoming)
        assert primary.doi == "10.1234/test"

    def test_merge_preserves_primary_doi(self) -> None:
        """测试保留 primary DOI"""
        primary = Paper(
            title="Test",
            abstract="Abstract",
            url="",
            doi="10.1111/primary",
            authors="",
            source_platform="A",
        )
        incoming = Paper(
            title="Test",
            abstract="Abstract",
            url="",
            doi="10.9999/incoming",
            authors="",
            source_platform="B",
        )

        _merge_into(primary, incoming)
        assert primary.doi == "10.1111/primary"
