"""测试 paper_search/platforms/ 下的平台搜索器"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import xml.etree.ElementTree as ET

from src.paper_search.config import Settings
from src.paper_search.http_client import HTTPClient
from src.paper_search.models import Paper
from src.paper_search.platforms import arxiv, core, crossref, openalex, pubmed, semanticscholar


# ============================================================================
# arXiv 平台测试
# ============================================================================


@pytest.mark.asyncio
class TestArxivPlatform:
    """arXiv 平台搜索器测试"""

    async def test_search_arxiv_with_valid_response(self) -> None:
        """测试有效的 arXiv 响应"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom"
              xmlns:arxiv="http://arxiv.org/schemas/atom">
            <entry>
                <title>Test Paper Title</title>
                <summary>This is a test abstract.</summary>
                <id>https://arxiv.org/abs/2401.12345</id>
                <arxiv:doi>10.1234/arxiv.2401.12345</arxiv:doi>
                <author>
                    <name>John Doe</name>
                </author>
                <author>
                    <name>Jane Smith</name>
                </author>
            </entry>
        </feed>
        """
        mock_client.get_text = AsyncMock(return_value=mock_xml)

        settings = Settings()
        results = await arxiv.search_arxiv(
            mock_client, query="machine learning", limit=10, settings=settings
        )

        assert len(results) == 1
        paper = results[0]
        assert paper.title == "Test Paper Title"
        assert paper.abstract == "This is a test abstract."
        assert paper.url == "https://arxiv.org/abs/2401.12345"
        assert paper.doi == "10.1234/arxiv.2401.12345"
        assert paper.authors == "John Doe; Jane Smith"
        assert paper.source_platform == "arXiv"
        assert paper.oa_paper_url == "https://arxiv.org/pdf/2401.12345.pdf"

    async def test_search_arxiv_with_empty_response(self) -> None:
        """测试空响应"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_client.get_text = AsyncMock(return_value="")

        settings = Settings()
        results = await arxiv.search_arxiv(
            mock_client, query="test", limit=10, settings=settings
        )

        assert results == []

    async def test_search_arxiv_with_invalid_xml(self) -> None:
        """测试无效 XML"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_client.get_text = AsyncMock(return_value="<invalid>xml")

        settings = Settings()
        results = await arxiv.search_arxiv(
            mock_client, query="test", limit=10, settings=settings
        )

        assert results == []

    async def test_search_arxiv_with_no_entries(self) -> None:
        """测试无结果条目"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
        </feed>
        """
        mock_client.get_text = AsyncMock(return_value=mock_xml)

        settings = Settings()
        results = await arxiv.search_arxiv(
            mock_client, query="test", limit=10, settings=settings
        )

        assert results == []

    async def test_search_arxiv_fallback_to_http(self) -> None:
        """测试 HTTPS 失败时回退到 HTTP"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom"
              xmlns:arxiv="http://arxiv.org/schemas/atom">
            <entry>
                <title>Fallback Test</title>
                <summary>Test abstract</summary>
                <id>https://arxiv.org/abs/2401.00001</id>
                <author><name>Test Author</name></author>
            </entry>
        </feed>
        """
        call_count = 0

        async def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise Exception("HTTPS failed")
            return mock_xml

        mock_client.get_text = AsyncMock(side_effect=side_effect)

        settings = Settings()
        results = await arxiv.search_arxiv(
            mock_client, query="test", limit=10, settings=settings
        )

        assert len(results) == 1
        assert call_count == 2

    async def test_arxiv_pdf_url_extraction(self) -> None:
        """测试 arXiv PDF URL 提取"""
        assert arxiv._arxiv_pdf_url("https://arxiv.org/abs/2401.12345") == "https://arxiv.org/pdf/2401.12345.pdf"
        assert arxiv._arxiv_pdf_url("https://arxiv.org/abs/2401.12345v1") == "https://arxiv.org/pdf/2401.12345v1.pdf"
        assert arxiv._arxiv_pdf_url("https://arxiv.org/abs/cs/2401.12345") == "https://arxiv.org/pdf/cs/2401.12345.pdf"
        assert arxiv._arxiv_pdf_url("https://example.com/not-arxiv") is None
        assert arxiv._arxiv_pdf_url("") is None
        assert arxiv._arxiv_pdf_url("https://arxiv.org/abs/") is None


# ============================================================================
# OpenAlex 平台测试
# ============================================================================


@pytest.mark.asyncio
class TestOpenAlexPlatform:
    """OpenAlex 平台搜索器测试"""

    async def test_search_openalex_with_valid_response(self) -> None:
        """测试有效的 OpenAlex 响应"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "results": [
                {
                    "title": "  Test Paper Title  ",
                    "abstract_inverted_index": {
                        "Test": [0], "abstract": [1], "content": [2]
                    },
                    "doi": "10.1234/test.1234",
                    "primary_location": {
                        "landing_page_url": "https://example.com/paper"
                    },
                    "authorships": [
                        {
                            "author": {
                                "display_name": "John Doe"
                            }
                        },
                        {
                            "author": {
                                "display_name": "Jane Smith"
                            }
                        }
                    ]
                }
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await openalex.search_openalex(
            mock_client, query="machine learning", limit=10, settings=settings
        )

        assert len(results) == 1
        paper = results[0]
        assert paper.title == "Test Paper Title"
        assert paper.abstract == "Test abstract content"
        assert paper.doi == "10.1234/test.1234"
        assert paper.url == "https://example.com/paper"
        assert paper.authors == "John Doe; Jane Smith"
        assert paper.source_platform == "OpenAlex"

    async def test_search_openalex_with_no_results(self) -> None:
        """测试无结果"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {"results": []}
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await openalex.search_openalex(
            mock_client, query="test", limit=10, settings=settings
        )

        assert results == []

    async def test_search_openalex_with_missing_fields(self) -> None:
        """测试缺失字段"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "results": [
                {
                    "title": "Minimal Paper",
                    "id": "https://openalex.org/W12345",
                    "authorships": []
                }
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await openalex.search_openalex(
            mock_client, query="test", limit=10, settings=settings
        )

        assert len(results) == 1
        paper = results[0]
        assert paper.title == "Minimal Paper"
        assert paper.url == "https://openalex.org/W12345"

    async def test_search_openalex_respects_limit(self) -> None:
        """测试尊重 limit 参数"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "results": [
                {"title": f"Paper {i}", "id": f"https://openalex.org/W{i}"}
                for i in range(20)
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await openalex.search_openalex(
            mock_client, query="test", limit=5, settings=settings
        )

        assert len(results) == 5


# ============================================================================
# SemanticScholar 平台测试
# ============================================================================


@pytest.mark.asyncio
class TestSemanticScholarPlatform:
    """SemanticScholar 平台搜索器测试"""

    async def test_search_semanticscholar_with_valid_response(self) -> None:
        """测试有效的 SemanticScholar 响应"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "data": [
                {
                    "title": "Test Paper",
                    "abstract": "Test abstract",
                    "url": "https://example.com/paper",
                    "externalIds": {
                        "DOI": "10.1234/test.1234"
                    },
                    "authors": [
                        {"name": "John Doe"},
                        {"name": "Jane Smith"}
                    ],
                    "openAccessPdf": {
                        "url": "https://example.com/open.pdf"
                    }
                }
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await semanticscholar.search_semanticscholar(
            mock_client, query="test", limit=10, settings=settings
        )

        assert len(results) == 1
        paper = results[0]
        assert paper.title == "Test Paper"
        assert paper.abstract == "Test abstract"
        assert paper.doi == "10.1234/test.1234"
        assert paper.oa_paper_url == "https://example.com/open.pdf"
        assert paper.source_platform == "SemanticScholar"

    async def test_search_semanticscholar_with_api_key(self) -> None:
        """测试使用 API key"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {"data": []}
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings(semantic_api_key="test-key-123")
        await semanticscholar.search_semanticscholar(
            mock_client, query="test", limit=10, settings=settings
        )

        # 验证调用时包含了 API key
        mock_client.get_json.assert_called_once()
        call_kwargs = mock_client.get_json.call_args.kwargs
        assert "headers" in call_kwargs
        assert call_kwargs["headers"]["x-api-key"] == "test-key-123"

    async def test_search_semanticscholar_with_missing_authors(self) -> None:
        """测试缺失作者信息"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "data": [
                {
                    "title": "No Authors Paper",
                    "abstract": "Test",
                    "url": "https://example.com",
                    "externalIds": {},
                    "authors": []
                }
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await semanticscholar.search_semanticscholar(
            mock_client, query="test", limit=10, settings=settings
        )

        assert len(results) == 1
        assert results[0].authors == ""

    async def test_search_semanticscholar_with_empty_data(self) -> None:
        """测试空数据"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {"data": []}
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await semanticscholar.search_semanticscholar(
            mock_client, query="test", limit=10, settings=settings
        )

        assert results == []


# ============================================================================
# Crossref 平台测试
# ============================================================================


@pytest.mark.asyncio
class TestCrossrefPlatform:
    """Crossref 平台搜索器测试"""

    async def test_search_crossref_with_valid_response(self) -> None:
        """测试有效的 Crossref 响应"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "message": {
                "items": [
                    {
                        "title": ["Test Paper"],
                        "abstract": "<p>Test abstract with <i>HTML</i></p>",
                        "DOI": "10.1234/test.1234",
                        "URL": "https://example.com/paper",
                        "author": [
                            {"given": "John", "family": "Doe"},
                            {"given": "Jane", "family": "Smith"}
                        ]
                    }
                ]
            }
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await crossref.search_crossref(
            mock_client, query="test", limit=10, settings=settings
        )

        assert len(results) == 1
        paper = results[0]
        assert paper.title == "Test Paper"
        assert paper.abstract == "Test abstract with HTML"  # HTML stripped
        assert paper.doi == "10.1234/test.1234"
        assert paper.authors == "John Doe; Jane Smith"
        assert paper.source_platform == "Crossref"

    async def test_search_crossref_with_no_title(self) -> None:
        """测试缺失标题"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "message": {
                "items": [
                    {
                        "DOI": "10.1234/test.1234"
                    }
                ]
            }
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        results = await crossref.search_crossref(
            mock_client, query="test", limit=10, settings=settings
        )

        assert len(results) == 1
        assert results[0].title == ""

    async def test_guess_doi_from_crossref_with_match(self) -> None:
        """测试 DOI 猜测匹配"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "message": {
                "items": [
                    {
                        "title": ["Exact Title Match"],
                        "DOI": "10.1234/matched.1234",
                        "URL": "https://doi.org/10.1234/matched.1234",
                        "author": [{"given": "John", "family": "Doe"}]
                    }
                ]
            }
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        result = await crossref.guess_doi_from_crossref(
            mock_client, title="Exact Title Match", authors="John Doe", settings=settings
        )

        assert result is not None
        doi, url = result
        assert doi == "10.1234/matched.1234"
        assert url == "https://doi.org/10.1234/matched.1234"

    async def test_guess_doi_from_crossref_no_match(self) -> None:
        """测试 DOI 猜测无匹配"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "message": {
                "items": []
            }
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        result = await crossref.guess_doi_from_crossref(
            mock_client, title="Nonexistent Title", authors="", settings=settings
        )

        assert result is None

    async def test_guess_doi_low_similarity_score(self) -> None:
        """测试低相似度分数不匹配"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "message": {
                "items": [
                    {
                        "title": ["Completely Different Title"],
                        "DOI": "10.1234/different.1234",
                    }
                ]
            }
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        settings = Settings()
        result = await crossref.guess_doi_from_crossref(
            mock_client, title="Original Title Here", authors="", settings=settings
        )

        # 相似度 < 0.90 应该返回 None
        assert result is None


# ============================================================================
# PubMed 平台测试
# ============================================================================


@pytest.mark.asyncio
class TestPubmedPlatform:
    """PubMed 平台搜索器测试"""

    async def test_search_pubmed_with_valid_response(self) -> None:
        """测试有效的 PubMed 响应"""
        mock_client = MagicMock(spec=HTTPClient)

        # esearch 响应
        esearch_data = {
            "esearchresult": {
                "idlist": ["12345678"]
            }
        }

        # efetch XML 响应
        efetch_xml = """<?xml version="1.0"?>
        <PubmedArticleSet>
            <PubmedArticle>
                <MedlineCitation>
                    <PMID>12345678</PMID>
                    <Article>
                        <ArticleTitle>Test Paper Title</ArticleTitle>
                        <Abstract>
                            <AbstractText>This is the abstract.</AbstractText>
                        </Abstract>
                        <AuthorList>
                            <Author>
                                <LastName>Doe</LastName>
                                <ForeName>John</ForeName>
                            </Author>
                            <Author>
                                <CollectiveName>Test Collective</CollectiveName>
                            </Author>
                        </AuthorList>
                    </Article>
                </MedlineCitation>
                <PubmedData>
                    <ArticleIdList>
                        <ArticleId IdType="doi">10.1234/test.1234</ArticleId>
                    </ArticleIdList>
                </PubmedData>
            </PubmedArticle>
        </PubmedArticleSet>
        """

        call_count = [0]

        async def mock_get_json(url, params):
            return esearch_data

        async def mock_get_text(url, params):
            call_count[0] += 1
            return efetch_xml

        mock_client.get_json = AsyncMock(side_effect=mock_get_json)
        mock_client.get_text = AsyncMock(side_effect=mock_get_text)

        settings = Settings()
        results = await pubmed.search_pubmed(
            mock_client, query="cancer", limit=10, settings=settings
        )

        assert len(results) == 1
        paper = results[0]
        assert paper.title == "Test Paper Title"
        assert paper.abstract == "This is the abstract."
        assert paper.url == "https://pubmed.ncbi.nlm.nih.gov/12345678/"
        assert paper.doi == "10.1234/test.1234"
        assert "John Doe" in paper.authors
        assert "Test Collective" in paper.authors
        assert paper.source_platform == "PubMed"

    async def test_search_pubmed_with_no_results(self) -> None:
        """测试无结果"""
        mock_client = MagicMock(spec=HTTPClient)
        esearch_data = {
            "esearchresult": {
                "idlist": []
            }
        }
        mock_client.get_json = AsyncMock(return_value=esearch_data)

        settings = Settings()
        results = await pubmed.search_pubmed(
            mock_client, query="test", limit=10, settings=settings
        )

        assert results == []

    async def test_extract_pubmed_doi_from_article_id(self) -> None:
        """测试从 ArticleId 提取 DOI"""
        xml = """<?xml version="1.0"?>
        <article>
            <PubmedData>
                <ArticleIdList>
                    <ArticleId IdType="doi">10.1234/test.doi</ArticleId>
                </ArticleIdList>
            </PubmedData>
        </article>
        """
        element = ET.fromstring(xml)
        doi = pubmed._extract_doi(element)
        assert doi == "10.1234/test.doi"

    async def test_extract_pubmed_doi_from_elocation(self) -> None:
        """测试从 ELocationID 提取 DOI"""
        xml = """<?xml version="1.0"?>
        <article>
            <MedlineCitation>
                <Article>
                    <ELocationID EIdType="doi">10.1234/test.eloc</ELocationID>
                </Article>
            </MedlineCitation>
        </article>
        """
        element = ET.fromstring(xml)
        doi = pubmed._extract_doi(element)
        assert doi == "10.1234/test.eloc"

    async def test_extract_pubmed_abstract_with_label(self) -> None:
        """测试提取带标签的摘要"""
        xml = """<?xml version="1.0"?>
        <article>
            <MedlineCitation>
                <Article>
                    <Abstract>
                        <AbstractText Label="BACKGROUND">Background text.</AbstractText>
                        <AbstractText Label="METHODS">Methods text.</AbstractText>
                    </Abstract>
                </Article>
            </MedlineCitation>
        </article>
        """
        element = ET.fromstring(xml)
        abstract = pubmed._extract_abstract(element)
        assert "BACKGROUND: Background text." in abstract
        assert "METHODS: Methods text." in abstract


# ============================================================================
# Core 平台测试 (OA URL 发现)
# ============================================================================


@pytest.mark.asyncio
class TestCorePlatform:
    """Core 平台测试 (OA URL 发现)"""

    async def test_core_find_oa_url_with_valid_response(self) -> None:
        """测试有效的 Core API 响应"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "results": [
                {
                    "downloadUrl": "https://example.com/paper.pdf"
                }
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        result = await core.core_find_oa_url(
            mock_client,
            doi="10.1234/test.1234",
            title="Test Paper",
            api_key="test-key"
        )

        assert result == "https://example.com/paper.pdf"

    async def test_core_find_oa_url_with_source_fulltext(self) -> None:
        """测试使用 sourceFulltextUrls"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {
            "results": [
                {
                    "sourceFulltextUrls": "https://example.com/fulltext.pdf"
                }
            ]
        }
        mock_client.get_json = AsyncMock(return_value=mock_data)

        result = await core.core_find_oa_url(
            mock_client,
            doi="",
            title="Test Paper",
            api_key="test-key"
        )

        assert result == "https://example.com/fulltext.pdf"

    async def test_core_find_oa_url_no_api_key(self) -> None:
        """测试无 API key"""
        mock_client = MagicMock(spec=HTTPClient)

        result = await core.core_find_oa_url(
            mock_client,
            doi="10.1234/test.1234",
            title="Test",
            api_key=""
        )

        assert result is None
        mock_client.get_json.assert_not_awaited()

    async def test_core_find_oa_url_no_results(self) -> None:
        """测试无结果"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_data = {"results": []}
        mock_client.get_json = AsyncMock(return_value=mock_data)

        result = await core.core_find_oa_url(
            mock_client,
            doi="10.1234/test.1234",
            title="Test",
            api_key="test-key"
        )

        assert result is None

    async def test_core_find_oa_url_request_failure(self) -> None:
        """测试请求失败"""
        mock_client = MagicMock(spec=HTTPClient)
        mock_client.get_json = AsyncMock(side_effect=Exception("Network error"))

        result = await core.core_find_oa_url(
            mock_client,
            doi="10.1234/test.1234",
            title="Test",
            api_key="test-key"
        )

        assert result is None
