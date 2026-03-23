"""测试 Google Scholar 平台搜索器"""
from unittest.mock import AsyncMock, patch

import pytest

from src.paper_search.platforms.google_scholar import (
    _authors_from_publication_info,
    _extract_doi,
    _oa_pdf_url,
    search_google_scholar,
)
from src.paper_search.models import Paper
from src.paper_search.config import Settings


@pytest.mark.unit
class TestExtractDOI:
    """DOI 提取测试"""

    def test_extract_doi_from_text(self) -> None:
        """测试从文本中提取 DOI"""
        text = "Some text 10.1234/example.doi.123 more text"
        result = _extract_doi(text)
        assert result == "10.1234/example.doi.123"

    def test_extract_doi_from_doi_url(self) -> None:
        """测试从 doi.org URL 提取 DOI"""
        url = "https://doi.org/10.1234/example.5678"
        result = _extract_doi(url)
        assert result == "10.1234/example.5678"

    def test_extract_doi_no_doi(self) -> None:
        """测试没有 DOI 的情况"""
        text = "No DOI here"
        result = _extract_doi(text)
        assert result == ""

    def test_extract_doi_empty_input(self) -> None:
        """测试空输入"""
        result = _extract_doi("")
        assert result == ""

    def test_extract_doi_from_multiple_texts(self) -> None:
        """测试从多个文本中提取第一个 DOI"""
        result = _extract_doi("No DOI here", "10.1234/first", "10.5678/second")
        assert result == "10.1234/first"


@pytest.mark.unit
class TestAuthorsFromPublicationInfo:
    """作者信息提取测试"""

    def test_authors_from_dict_list(self) -> None:
        """测试从字典列表提取作者"""
        pub_info = {
            "authors": [
                {"name": "John Doe"},
                {"name": "Jane Smith"},
            ]
        }
        result = _authors_from_publication_info(pub_info)
        assert result == "John Doe; Jane Smith"

    def test_authors_from_summary(self) -> None:
        """测试从 summary 提取作者"""
        pub_info = {"summary": "John Doe - Title"}
        result = _authors_from_publication_info(pub_info)
        assert "John Doe" in result

    def test_authors_none_input(self) -> None:
        """测试 None 输入"""
        result = _authors_from_publication_info(None)
        assert result == ""


@pytest.mark.unit
class TestOAPdfURL:
    """开放获取 PDF URL 提取测试"""

    def test_oa_pdf_url_from_resources_pdf_format(self) -> None:
        """测试从 resources 中提取 PDF 格式链接"""
        item = {
            "resources": [
                {"link": "https://example.com/paper.pdf", "file_format": "PDF"}
            ]
        }
        result = _oa_pdf_url(item)
        assert result == "https://example.com/paper.pdf"

    def test_oa_pdf_url_from_pdf_url_field(self) -> None:
        """测试从 pdf_url 字段提取"""
        item = {"pdf_url": "https://example.com/paper.pdf"}
        result = _oa_pdf_url(item)
        assert result == "https://example.com/paper.pdf"

    def test_oa_pdf_url_no_resources(self) -> None:
        """测试没有 resources 的情况"""
        item = {}
        result = _oa_pdf_url(item)
        assert result == ""


@pytest.mark.asyncio
class TestSearchGoogleScholar:
    """Google Scholar 搜索测试"""

    async def test_search_google_scholar_success(self) -> None:
        """测试成功的搜索"""
        mock_results = [
            {
                "title": "Test Paper",
                "snippet": "Test abstract",
                "link": "https://example.com/paper",
                "publication_info": {
                    "authors": [{"name": "John Doe"}]
                },
                "inline_links": {
                    "cited_by": {"total": 42}
                }
            }
        ]

        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=mock_results)):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert isinstance(result, list)
            assert len(result) == 1
            assert result[0].title == "Test Paper"
            assert result[0].source_platform == "GoogleScholar"
            assert result[0].extra.get("cited_by") == 42

    async def test_search_google_scholar_empty_results(self) -> None:
        """测试空结果"""
        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=[])):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_google_scholar_exception_handling(self) -> None:
        """测试异常处理"""
        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(side_effect=Exception("Search error"))):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_google_scholar_non_list_response(self) -> None:
        """测试非列表响应"""
        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value={"data": "not a list"})):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_google_scholar_respects_limit(self) -> None:
        """测试遵守 limit 参数"""
        mock_results = [
            {"title": f"Paper {i}", "snippet": f"Abstract {i}", "link": f"https://example.com/{i}"}
            for i in range(20)
        ]

        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=mock_results)):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=5, settings=settings)

            assert len(result) == 5

    async def test_search_google_scholar_skip_non_dict_items(self) -> None:
        """测试跳过非字典项"""
        mock_results = [
            {"title": "Valid Paper", "snippet": "Abstract", "link": "https://example.com/1"},
            "not a dict",
            {"title": "Another Paper", "snippet": "Abstract", "link": "https://example.com/2"},
        ]

        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=mock_results)):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert len(result) == 2
            assert result[0].title == "Valid Paper"
            assert result[1].title == "Another Paper"

    async def test_search_google_scholar_skip_items_without_title(self) -> None:
        """测试跳过没有标题的项"""
        mock_results = [
            {"snippet": "Abstract", "link": "https://example.com/1"},
            {"title": "Valid Paper", "snippet": "Abstract", "link": "https://example.com/2"},
        ]

        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=mock_results)):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert len(result) == 1
            assert result[0].title == "Valid Paper"

    async def test_search_google_scholar_extract_doi_from_snippet(self) -> None:
        """测试从摘要中提取 DOI"""
        mock_results = [
            {
                "title": "Test Paper",
                "snippet": "Abstract with DOI 10.1234/test.5678",
                "link": "https://example.com/paper"
            }
        ]

        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=mock_results)):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert len(result) == 1
            assert result[0].doi == "10.1234/test.5678"

    async def test_search_google_scholar_construct_doi_url(self) -> None:
        """测试构造 DOI URL"""
        mock_results = [
            {
                "title": "Test Paper",
                "snippet": "Abstract with DOI 10.1234/test.5678",
                "link": ""
            }
        ]

        with patch("src.paper_search.platforms.google_scholar.stable_search", new=AsyncMock(return_value=mock_results)):
            from src.paper_search.http_client import HTTPClient

            client = HTTPClient()
            settings = Settings()

            result = await search_google_scholar(client, query="test", limit=10, settings=settings)

            assert len(result) == 1
            assert result[0].url == "https://doi.org/10.1234/test.5678"
