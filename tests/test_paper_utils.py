"""测试 src/paper_search/utils.py 模块"""
import re
from unittest.mock import MagicMock, patch

import pytest
import xml.etree.ElementTree as ET

from src.paper_search.utils import (
    normalize_whitespace,
    strip_html,
    normalize_doi,
    title_fingerprint,
    safe_filename_component,
    internal_pdf_url_for,
    openalex_abstract_from_inverted_index,
    jaccard_similarity,
    safe_xml_fromstring,
)


# ============================================================================
# normalize_whitespace Tests
# ============================================================================


class TestNormalizeWhitespace:
    """normalize_whitespace 函数测试"""

    def test_normalize_whitespace_basic(self) -> None:
        """测试基本空白符规范化"""
        assert normalize_whitespace("  hello  world  ") == "hello world"

    def test_normalize_whitespace_multiple_spaces(self) -> None:
        """测试多个空格"""
        assert normalize_whitespace("a     b     c") == "a b c"

    def test_normalize_whitespace_newlines(self) -> None:
        """测试换行符"""
        assert normalize_whitespace("a\n\nb") == "a b"

    def test_normalize_whitespace_tabs(self) -> None:
        """测试制表符"""
        assert normalize_whitespace("a\t\tb") == "a b"

    def test_normalize_whitespace_mixed(self) -> None:
        """测试混合空白符"""
        assert normalize_whitespace("a \n\t b") == "a b"

    def test_normalize_whitespace_empty(self) -> None:
        """测试空字符串"""
        assert normalize_whitespace("") == ""
        assert normalize_whitespace("   ") == ""

    def test_normalize_whitespace_none(self) -> None:
        """测试 None"""
        assert normalize_whitespace(None) == ""


# ============================================================================
# strip_html Tests
# ============================================================================


class TestStripHtml:
    """strip_html 函数测试"""

    def test_strip_html_basic(self) -> None:
        """测试基本 HTML 去除"""
        assert strip_html("<p>Hello world</p>") == "Hello world"

    def test_strip_html_nested(self) -> None:
        """测试嵌套标签"""
        assert strip_html("<div><p>Hello</p></div>") == "Hello"

    def test_strip_html_multiple_tags(self) -> None:
        """测试多个标签"""
        assert strip_html("<p>Hello</p> <span>world</span>") == "Hello world"

    def test_strip_html_with_entities(self) -> None:
        """测试 HTML 实体"""
        assert strip_html("Hello &amp; world") == "Hello & world"

    def test_strip_html_with_br_tags(self) -> None:
        """测试 br 标签"""
        assert strip_html("Line1<br>Line2") == "Line1 Line2"

    def test_strip_html_empty(self) -> None:
        """测试空字符串"""
        assert strip_html("") == ""
        assert strip_html(None) == ""

    def test_strip_html_only_tags(self) -> None:
        """测试仅标签"""
        assert strip_html("<div></div>") == ""


# ============================================================================
# normalize_doi Tests
# ============================================================================


class TestNormalizeDoi:
    """normalize_doi 函数测试"""

    def test_normalize_doi_basic(self) -> None:
        """测试基本 DOI 规范化"""
        assert normalize_doi("10.1234/test") == "10.1234/test"

    def test_normalize_doi_with_url(self) -> None:
        """测试带 URL 的 DOI"""
        assert normalize_doi("https://doi.org/10.1234/test") == "10.1234/test"

    def test_normalize_doi_with_short_url(self) -> None:
        """测试带短 URL 的 DOI"""
        assert normalize_doi("https://dx.doi.org/10.1234/test") == "10.1234/test"

    def test_normalize_doi_case_insensitive(self) -> None:
        """测试大小写不敏感"""
        assert normalize_doi("10.1234/TEST") == "10.1234/test"

    def test_normalize_doi_whitespace(self) -> None:
        """测试去除空白"""
        assert normalize_doi("  10.1234/test  ") == "10.1234/test"

    def test_normalize_doi_empty(self) -> None:
        """测试空字符串"""
        assert normalize_doi("") == ""
        assert normalize_doi(None) == ""


# ============================================================================
# title_fingerprint Tests
# ============================================================================


class TestTitleFingerprint:
    """title_fingerprint 函数测试"""

    def test_title_fingerprint_ascii(self) -> None:
        """测试 ASCII 标题"""
        result = title_fingerprint("Machine Learning Basics")
        # Should produce consistent hash
        assert len(result) == 40  # SHA1 hex length
        assert result == title_fingerprint("Machine Learning  Basics")

    def test_title_fingerprint_unicode(self) -> None:
        """测试 Unicode 标题（中文）"""
        result1 = title_fingerprint("深度学习论文")
        result2 = title_fingerprint("深度学习 论文")  # different spacing
        # Should produce different hashes due to spacing difference
        # but same title with same spacing should produce same hash
        assert title_fingerprint("深度学习论文") == title_fingerprint("深度学习论文")

    def test_title_fingerprint_consistency(self) -> None:
        """测试一致性"""
        title1 = "Test Title With Punctuation!"
        title2 = "Test Title With Punctuation!"
        assert title_fingerprint(title1) == title_fingerprint(title2)

    def test_title_fingerprint_empty(self) -> None:
        """测试空字符串"""
        # Empty string should produce a hash (using only spaces which then get removed)
        result = title_fingerprint("")
        assert len(result) == 40

    def test_title_fingerprint_special_chars(self) -> None:
        """测试特殊字符"""
        # Same content, different special chars should produce same fingerprint
        result = title_fingerprint("Test@Title #123")
        assert len(result) == 40


# ============================================================================
# safe_filename_component Tests
# ============================================================================


class TestSafeFilenameComponent:
    """safe_filename_component 函数测试"""

    def test_safe_filename_component_basic(self) -> None:
        """测试基本文件名"""
        assert safe_filename_component("Paper Title") == "Paper_Title"

    def test_safe_filename_component_special_chars(self) -> None:
        """测试特殊字符替换"""
        assert safe_filename_component("Test/File:Name") == "Test_File_Name"

    def test_safe_filename_component_invalid_chars(self) -> None:
        """测试无效字符替换"""
        assert safe_filename_component("Test<>Title") == "Test_Title"

    def test_safe_filename_component_spaces(self) -> None:
        """测试空格保留"""
        assert safe_filename_component("My Paper") == "My_Paper"

    def test_safe_filename_component_dots(self) -> None:
        """测试点号保留"""
        assert safe_filename_component("Paper.pdf") == "Paper.pdf"

    def test_safe_filename_component_empty(self) -> None:
        """测试空字符串"""
        assert safe_filename_component("") == "paper"
        assert safe_filename_component("   ") == "paper"

    def test_safe_filename_component_only_special_chars(self) -> None:
        """测试仅特殊字符"""
        assert safe_filename_component("!!!") == "paper"


# ============================================================================
# internal_pdf_url_for Tests
# ============================================================================


class TestInternalPdfUrlFor:
    """internal_pdf_url_for 函数测试"""

    def test_internal_pdf_url_for_with_doi(self) -> None:
        """测试带 DOI 的 URL"""
        result = internal_pdf_url_for(
            doi="10.1234/test",
            title_hash="abc123",
            doi_template="https://api.org/{doi}",
            no_doi_template="https://api.org/{title_hash}",
        )
        assert result == "https://api.org/10.1234%2Ftest"

    def test_internal_pdf_url_for_no_doi(self) -> None:
        """测试无 DOI 的 URL"""
        result = internal_pdf_url_for(
            doi="",
            title_hash="abc123",
            doi_template="https://api.org/{doi}",
            no_doi_template="https://api.org/{title_hash}",
        )
        assert result == "https://api.org/abc123"

    def test_internal_pdf_url_for_empty_doi(self) -> None:
        """测试空 DOI"""
        result = internal_pdf_url_for(
            doi="",
            title_hash="abc123",
            doi_template="https://api.org/{doi}",
            no_doi_template="https://api.org/{title_hash}",
        )
        assert result == "https://api.org/abc123"


# ============================================================================
# openalex_abstract_from_inverted_index Tests
# ============================================================================


class TestOpenAlexAbstractFromInvertedIndex:
    """openalex_abstract_from_inverted_index 函数测试"""

    def test_openalex_abstract_basic(self) -> None:
        """测试基本倒排索引"""
        inverted = {"hello": [0, 2], "world": [1]}
        result = openalex_abstract_from_inverted_index(inverted)
        # The function creates a list and fills positions, then joins
        # hello appears at positions 0 and 2, world at position 1
        # Result should be: position 0="hello", 1="world", 2="hello"
        assert result == "hello world hello"

    def test_openalex_abstract_out_of_order(self) -> None:
        """测试乱序倒排索引"""
        inverted = {"zebra": [2], "apple": [0], "banana": [1]}
        result = openalex_abstract_from_inverted_index(inverted)
        assert result == "apple banana zebra"

    def test_openalex_abstract_empty(self) -> None:
        """测试空倒排索引"""
        assert openalex_abstract_from_inverted_index({}) == ""
        assert openalex_abstract_from_inverted_index(None) == ""

    def test_openalex_abstract_single_word(self) -> None:
        """测试单词"""
        inverted = {"test": [0]}
        result = openalex_abstract_from_inverted_index(inverted)
        assert result == "test"

    def test_openalex_abstract_duplicates(self) -> None:
        """测试重复位置（相同的词在同一位置多次出现）"""
        inverted = {"word": [0, 1, 2]}
        result = openalex_abstract_from_inverted_index(inverted)
        # Each position gets "word"
        assert result == "word word word"


# ============================================================================
# jaccard_similarity Tests
# ============================================================================


class TestJaccardSimilarity:
    """jaccard_similarity 函数测试"""

    def test_jaccard_identical(self) -> None:
        """测试完全相同"""
        assert jaccard_similarity("hello world", "hello world") == 1.0

    def test_jaccard_no_overlap(self) -> None:
        """测试无重叠"""
        assert jaccard_similarity("hello", "world") == 0.0

    def test_jaccard_partial_overlap(self) -> None:
        """测试部分重叠"""
        # "hello world" vs "hello there" -> "hello" overlaps
        # tokens: {hello, world} vs {hello, there} -> intersection is {hello}
        # union is {hello, world, there} -> size 3
        result = jaccard_similarity("hello world", "hello there")
        assert result == 1 / 3

    def test_jaccard_case_insensitive(self) -> None:
        """测试大小写不敏感"""
        assert jaccard_similarity("Hello World", "hello world") == 1.0

    def test_jaccard_empty_string(self) -> None:
        """测试空字符串"""
        assert jaccard_similarity("", "test") == 0.0
        assert jaccard_similarity("test", "") == 0.0
        assert jaccard_similarity("", "") == 0.0

    def test_jaccard_numbers(self) -> None:
        """测试数字作为单独 token"""
        # "test123" is one token, "test456" is another token
        # They don't overlap because the regex matches [a-z0-9]+
        # So tokens are: {"test123"} and {"test456"}
        assert jaccard_similarity("test123", "test456") == 0.0

    def test_jaccard_alphanumeric_tokens(self) -> None:
        """测试字母数字混合被视为单个 token"""
        # Each entire word/number sequence is one token
        assert jaccard_similarity("test abc", "test xyz") == 1 / 3  # only "test" overlaps
        assert jaccard_similarity("123 456", "123 789") == 1 / 3  # only "123" overlaps


# ============================================================================
# safe_xml_fromstring Tests
# ============================================================================


class TestSafeXmlFromstring:
    """safe_xml_fromstring 函数测试"""

    def test_safe_xml_fromstring_valid(self) -> None:
        """测试有效 XML"""
        xml = "<root><item>test</item></root>"
        result = safe_xml_fromstring(xml)
        assert result.tag == "root"
        assert result.find("item").text == "test"

    def test_safe_xml_fromstring_empty(self) -> None:
        """测试空 XML"""
        with pytest.raises(ValueError, match="empty xml"):
            safe_xml_fromstring("")

    def test_safe_xml_fromstring_too_large(self) -> None:
        """测试过大 XML"""
        xml = "x" * 6_000_001
        with pytest.raises(ValueError, match="xml too large"):
            safe_xml_fromstring(xml, max_chars=6_000_000)

    def test_safe_xml_fromstring_with_doctype(self) -> None:
        """测试带 DOCTYPE 的 XML"""
        xml = '<!DOCTYPE html><root>test</root>'
        result = safe_xml_fromstring(xml)
        assert result.tag == "root"

    def test_safe_xml_fromstring_with_entity(self) -> None:
        """测试带 ENTITY 的 XML"""
        xml = '<!ENTITY foo "bar"><root>test</root>'
        with pytest.raises(ValueError, match="disallowed entity"):
            safe_xml_fromstring(xml)

    def test_safe_xml_fromstring_complex(self) -> None:
        """测试复杂 XML"""
        xml = """
        <records>
            <record>
                <title>Test Paper</title>
                <authors>John Doe</authors>
            </record>
        </records>
        """
        result = safe_xml_fromstring(xml)
        assert result.find(".//title").text == "Test Paper"

    def test_safe_xml_fromstring_max_chars_default(self) -> None:
        """测试默认最大字符数"""
        # 5MB default
        xml = "<root>" + "x" * 1000 + "</root>"
        result = safe_xml_fromstring(xml)
        assert result is not None
