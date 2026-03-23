"""测试 InfoXMed 平台"""
from unittest.mock import AsyncMock, patch

import pytest

from src.paper_search.platforms.infoxmed import _coalesce, search_infoxmed
from src.paper_search.config import Settings


@pytest.mark.unit
class TestCoalesce:
    """Coalesce 工具函数测试"""

    def test_coalesce_first_value(self) -> None:
        """测试返回第一个非空值"""
        result = _coalesce("", "second", "third")
        assert result == "second"

    def test_coalesce_first_non_empty(self) -> None:
        """测试返回第一个非空字符串"""
        result = _coalesce("first", "second", "third")
        assert result == "first"

    def test_coalesce_all_empty(self) -> None:
        """测试全部为空时返回空字符串"""
        result = _coalesce("", "", "")
        assert result == ""

    def test_coalesce_none_values(self) -> None:
        """测试 None 值"""
        result = _coalesce(None, "second", None)
        assert result == "second"

    def test_coalesce_all_none(self) -> None:
        """测试全部为 None"""
        result = _coalesce(None, None, None)
        assert result == ""


@pytest.mark.asyncio
class TestSearchInfoXMed:
    """InfoXMed 搜索测试"""

    async def test_search_infoxmed_success(self) -> None:
        """测试成功的搜索"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "Test Paper Title",
                        "docTitleZh": "测试论文标题",
                        "docAbstract": "Test abstract",
                        "docAbstractZh": "测试摘要",
                        "docDoi": "10.1234/test.5678",
                        "pmid": "12345678",
                        "docAuthor": "John Doe; Jane Smith",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert isinstance(result, list)
            assert len(result) == 1
            assert result[0].title == "测试论文标题"
            assert result[0].abstract == "测试摘要"
            assert result[0].doi == "10.1234/test.5678"

    async def test_search_infoxmed_prefer_chinese_title(self) -> None:
        """测试优先使用中文标题"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "English Title",
                        "docTitleZh": "中文标题",
                        "docAbstract": "English abstract",
                        "docAbstractZh": "中文摘要",
                        "docDoi": "10.1234/test.5678",
                        "pmid": "12345678",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result[0].title == "中文标题"
            assert result[0].abstract == "中文摘要"

    async def test_search_infoxmed_fallback_to_english(self) -> None:
        """测试中文为空时回退到英文"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "English Title",
                        "docTitleZh": "",
                        "docAbstract": "English abstract",
                        "docAbstractZh": "",
                        "docDoi": "10.1234/test.5678",
                        "pmid": "12345678",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result[0].title == "English Title"
            assert result[0].abstract == "English abstract"

    async def test_search_infoxmed_non_dict_response(self) -> None:
        """测试非字典响应"""
        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value="not a dict")
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_infoxmed_non_zero_code(self) -> None:
        """测试非零返回码"""
        mock_data = {"code": "1", "message": "Error"}

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_infoxmed_empty_records(self) -> None:
        """测试空记录列表"""
        mock_data = {
            "code": "0",
            "data": {
                "records": []
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_infoxmed_respects_limit(self) -> None:
        """测试遵守 limit 参数"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {"docTitle": f"Paper {i}", "docAbstract": f"Abstract {i}"}
                    for i in range(20)
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=5, settings=settings)

            assert len(result) == 5

    async def test_search_infoxmed_with_pmid_only(self) -> None:
        """测试只有 PMID 的情况"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "Test Paper",
                        "docAbstract": "Test abstract",
                        "pmid": "12345678",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert len(result) == 1
            assert result[0].url == "https://pubmed.ncbi.nlm.nih.gov/12345678/"

    async def test_search_infoxmed_with_doi_constructs_url(self) -> None:
        """测试使用 DOI 构造 URL"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "Test Paper",
                        "docAbstract": "Test abstract",
                        "docDoi": "10.1234/test.5678",
                        "pmid": "12345678",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert len(result) == 1
            assert result[0].url == "https://doi.org/10.1234/test.5678"

    async def test_search_infoxmed_authors_whitespace_normalization(self) -> None:
        """测试作者字段空白规范化"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "Test Paper",
                        "docAbstract": "Test abstract",
                        "docAuthor": "  John Doe  ;  Jane Smith  ",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            # normalize_whitespace 会处理空格
            assert len(result) == 1
            # 作者名应该被规范化（空格处理）
            assert "John Doe" in result[0].authors or "Jane Smith" in result[0].authors

    async def test_search_infoxmed_no_doi_or_pmid(self) -> None:
        """测试没有 DOI 或 PMID 的情况"""
        mock_data = {
            "code": "0",
            "data": {
                "records": [
                    {
                        "docTitle": "Test Paper",
                        "docAbstract": "Test abstract",
                    }
                ]
            }
        }

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert len(result) == 1
            assert result[0].url == ""
            assert result[0].doi == ""

    async def test_search_infoxmed_null_data_field(self) -> None:
        """测试 null data 字段"""
        mock_data = {"code": "0", "data": None}

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result == []

    async def test_search_infoxmed_null_records_field(self) -> None:
        """测试 null records 字段"""
        mock_data = {"code": "0", "data": {"records": None}}

        with patch("src.paper_search.platforms.infoxmed.HTTPClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.post_json = AsyncMock(return_value=mock_data)
            mock_client_class.return_value = mock_client

            settings = Settings()

            result = await search_infoxmed(mock_client, query="test", limit=10, settings=settings)

            assert result == []
