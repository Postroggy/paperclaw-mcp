"""测试 src/patent_search/platforms/lens_org.py 模块"""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.patent_search.platforms.lens_org import (
    search_lens_patents,
    _parse_patent,
)
from src.patent_search.models import Patent


# ============================================================================
# _parse_patent Tests
# ============================================================================


class TestParsePatent:
    """_parse_patent 函数测试"""

    def test_parse_patent_full_data(self) -> None:
        """测试完整数据解析"""
        item = {
            "lens_id": "123-456-789-012-345",
            "date_published": "2024-01-15",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "20240012345",
                    "kind": "A1",
                    "date": "2024-01-15",
                },
                "application_reference": {
                    "jurisdiction": "US",
                    "doc_number": "20231567890",
                    "kind": "A",
                    "date": "2023-06-15",
                },
                "application_number": "15/678,901",
                "invention_title": [
                    {"text": "Test Patent Title", "lang": "en"}
                ],
                "parties": {
                    "applicants": [
                        {
                            "residence": "US",
                            "extracted_name": {"value": "TEST CORP"},
                        }
                    ],
                    "inventors": [
                        {
                            "residence": "US",
                            "sequence": 1,
                            "extracted_name": {"value": "SMITH JOHN"},
                        },
                        {
                            "residence": "US",
                            "sequence": 2,
                            "extracted_name": {"value": "DOE JANE"},
                        },
                    ],
                },
                "classifications_ipcr": {
                    "classifications": [
                        {"symbol": "C07K14/575"},
                        {"symbol": "A61K38/00"},
                    ]
                },
                "classifications_cpc": {
                    "classifications": [
                        {"symbol": "C07K14/5759"},
                    ]
                },
                "priority_claims": {
                    "claims": [
                        {"jurisdiction": "US", "doc_number": "20231567890", "date": "2023-06-15"}
                    ],
                    "earliest_claim": {"date": "2023-06-15"},
                },
            },
            "legal_status": {
                "patent_status": "pending",
            },
            "abstract": [
                {"text": "This is a test abstract for the patent.", "lang": "en"}
            ],
            "description": {
                "text": "This is a detailed description of the patent invention.",
            },
        }

        result = _parse_patent(item)

        assert isinstance(result, Patent)
        assert result.title == "Test Patent Title"
        assert result.abstract == "This is a test abstract for the patent."
        assert result.patent_number == "US20240012345A1"
        assert result.application_number == "US20231567890A"
        assert result.assignee == "TEST CORP"
        assert result.inventors == "SMITH JOHN; DOE JANE"
        assert result.publication_date == "2024-01-15"
        assert result.filing_date == "2023-06-15"
        assert result.priority_date == "2023-06-15"
        assert result.ipc_codes == "C07K14/575; A61K38/00"
        assert result.cpc_codes == "C07K14/5759"
        assert result.status == "pending"
        assert result.url == "https://www.lens.org/lens/patent/123-456-789-012-345"
        assert result.source_platform == "LENS"
        assert result.extra["lens_id"] == "123-456-789-012-345"
        assert result.extra["description"] == "This is a detailed description of the patent invention."

    def test_parse_patent_minimal_data(self) -> None:
        """测试最小数据"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Minimal Patent"}],
            },
        }

        result = _parse_patent(item)

        assert isinstance(result, Patent)
        assert result.title == "Minimal Patent"
        assert result.patent_number == "US1234567B2"
        assert result.abstract == ""
        assert result.assignee == ""
        assert result.inventors == ""

    def test_parse_patent_empty_item(self) -> None:
        """测试空数据"""
        result = _parse_patent({})
        assert result is None

    def test_parse_patent_none_item(self) -> None:
        """测试 None 数据"""
        result = _parse_patent(None)
        assert result is None

    def test_parse_patent_title_as_list(self) -> None:
        """测试标题是列表格式"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [
                    {"text": "First Title", "lang": "en"},
                    {"text": "Second Title", "lang": "fr"},
                ],
            },
        }

        result = _parse_patent(item)
        assert result.title == "First Title"

    def test_parse_patent_abstract_as_list(self) -> None:
        """测试摘要列表格式"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
            "abstract": [
                {"text": "Abstract text", "lang": "en"}
            ],
        }

        result = _parse_patent(item)
        assert result.abstract == "Abstract text"

    def test_parse_patent_abstract_as_dict(self) -> None:
        """测试摘要字典格式"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
            "abstract": {"text": "Abstract text"},
        }

        result = _parse_patent(item)
        assert result.abstract == "Abstract text"

    def test_parse_patent_no_abstract(self) -> None:
        """测试无摘要"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
        }

        result = _parse_patent(item)
        assert result.abstract == ""

    def test_parse_patent_applicants_list(self) -> None:
        """测试申请人列表"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
                "parties": {
                    "applicants": [
                        {"extracted_name": {"value": "COMPANY A"}},
                        {"extracted_name": {"value": "COMPANY B"}},
                    ]
                },
            },
        }

        result = _parse_patent(item)
        assert result.assignee == "COMPANY A; COMPANY B"

    def test_parse_patent_no_applicants(self) -> None:
        """测试无申请人"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
                "parties": {},
            },
        }

        result = _parse_patent(item)
        assert result.assignee == ""

    def test_parse_patent_inventors_list(self) -> None:
        """测试发明人列表"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
                "parties": {
                    "inventors": [
                        {"extracted_name": {"value": "INVENTOR ONE"}},
                        {"extracted_name": {"value": "INVENTOR TWO"}},
                        {"extracted_name": {"value": "INVENTOR THREE"}},
                    ]
                },
            },
        }

        result = _parse_patent(item)
        assert result.inventors == "INVENTOR ONE; INVENTOR TWO; INVENTOR THREE"

    def test_parse_patent_description_field(self) -> None:
        """测试 description 字段解析"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
            "description": {
                "text": "DETAILED DESCRIPTION: This patent describes...",
            },
        }

        result = _parse_patent(item)
        assert result.extra.get("description") == "DETAILED DESCRIPTION: This patent describes..."

    def test_parse_patent_no_description(self) -> None:
        """测试无 description 字段"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
        }

        result = _parse_patent(item)
        assert result.extra.get("description") == ""

    def test_parse_patent_classifications(self) -> None:
        """测试分类号解析"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
                "classifications_ipcr": {
                    "classifications": [
                        {"symbol": "A01K1/01"},
                        {"symbol": "A01K1/02"},
                    ]
                },
                "classifications_cpc": {
                    "classifications": [
                        {"symbol": "Y02A10/10"},
                    ]
                },
            },
        }

        result = _parse_patent(item)
        assert result.ipc_codes == "A01K1/01; A01K1/02"
        assert result.cpc_codes == "Y02A10/10"

    def test_parse_patent_priority_date(self) -> None:
        """测试优先权日"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
                "priority_claims": {
                    "earliest_claim": {"date": "2022-01-01"}
                },
            },
        }

        result = _parse_patent(item)
        assert result.priority_date == "2022-01-01"

    def test_parse_patent_no_priority_date(self) -> None:
        """测试无优先权日"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
        }

        result = _parse_patent(item)
        assert result.priority_date == ""

    def test_parse_patent_legal_status(self) -> None:
        """测试法律状态"""
        item = {
            "lens_id": "123-456-789-012-345",
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
            "legal_status": {"patent_status": "granted"},
        }

        result = _parse_patent(item)
        assert result.status == "granted"

    def test_parse_patent_url_without_lens_id(self) -> None:
        """测试无 lens_id 时的 URL"""
        item = {
            "biblio": {
                "publication_reference": {
                    "jurisdiction": "US",
                    "doc_number": "1234567",
                    "kind": "B2",
                },
                "invention_title": [{"text": "Test"}],
            },
        }

        result = _parse_patent(item)
        assert result.url == ""


# ============================================================================
# search_lens_patents Tests
# ============================================================================


@pytest.mark.asyncio
class TestSearchLensPatents:
    """search_lens_patents 函数测试"""

    async def test_search_lens_patents_success(self) -> None:
        """测试成功搜索"""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "total": 2,
            "data": [
                {
                    "lens_id": "123-456-789-012-345",
                    "date_published": "2024-01-15",
                    "biblio": {
                        "publication_reference": {
                            "jurisdiction": "US",
                            "doc_number": "20240012345",
                            "kind": "A1",
                        },
                        "invention_title": [{"text": "Patent 1"}],
                    },
                },
                {
                    "lens_id": "123-456-789-012-346",
                    "date_published": "2024-01-16",
                    "biblio": {
                        "publication_reference": {
                            "jurisdiction": "US",
                            "doc_number": "20240012346",
                            "kind": "A1",
                        },
                        "invention_title": [{"text": "Patent 2"}],
                    },
                },
            ],
        }

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get.return_value = mock_response

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "test-api-key"

                result = await search_lens_patents(
                    mock_client, query="test", limit=10, settings=None
                )

        assert len(result) == 2
        assert result[0].title == "Patent 1"
        assert result[1].title == "Patent 2"

    async def test_search_lens_patents_empty_results(self) -> None:
        """测试空结果"""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"total": 0, "data": []}

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get.return_value = mock_response

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "test-api-key"

                result = await search_lens_patents(
                    mock_client, query="test", limit=10, settings=None
                )

        assert result == []

    async def test_search_lens_patents_401_error(self) -> None:
        """测试认证失败"""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get.return_value = mock_response

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "invalid-key"

                with pytest.raises(Exception) as exc_info:
                    await search_lens_patents(
                        mock_client, query="test", limit=10, settings=None
                    )

        assert "认证失败" in str(exc_info.value)

    async def test_search_lens_patents_429_error(self) -> None:
        """测试配额用尽"""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get.return_value = mock_response

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "test-api-key"

                with pytest.raises(Exception) as exc_info:
                    await search_lens_patents(
                        mock_client, query="test", limit=10, settings=None
                    )

        assert "配额已用尽" in str(exc_info.value)

    async def test_search_lens_patents_other_error(self) -> None:
        """测试其他错误"""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get.return_value = mock_response

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "test-api-key"

                with pytest.raises(Exception) as exc_info:
                    await search_lens_patents(
                        mock_client, query="test", limit=10, settings=None
                    )

        assert "500" in str(exc_info.value)

    async def test_search_lens_patents_no_api_key(self) -> None:
        """测试无 API Key"""
        mock_client = MagicMock()

        with patch("src.config.Config") as mock_config:
            mock_config.LENS_API_KEY = None

            with pytest.raises(Exception) as exc_info:
                await search_lens_patents(
                    mock_client, query="test", limit=10, settings=None
                )

        assert "未配置" in str(exc_info.value)

    async def test_search_lens_patents_url_format(self) -> None:
        """测试 URL 格式正确"""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"total": 0, "data": []}

        captured_url = None

        async def capture_get(url, **kwargs):
            nonlocal captured_url
            captured_url = url
            return mock_response

        mock_httpx_client = MagicMock()
        mock_httpx_client.get = capture_get

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "test-api-key"

                await search_lens_patents(
                    mock_client, query="test query", limit=5, settings=None
                )

        # Verify URL format
        assert captured_url is not None
        assert "api.lens.org/patent/search" in captured_url
        assert "token=test-api-key" in captured_url
        assert "query=test+query" in captured_url or "query=test%20query" in captured_url
        assert "size=5" in captured_url
        assert "include=" in captured_url
        # 括号会被 URL 编码
        assert "sort=desc%28year_published%29" in captured_url or "sort=desc(year_published)" in captured_url

    async def test_search_lens_patents_respects_limit(self) -> None:
        """测试 limit 参数生效"""
        mock_client = MagicMock()

        # 返回 20 条数据
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "total": 20,
            "data": [
                {
                    "lens_id": f"123-456-789-012-34{i}",
                    "biblio": {
                        "publication_reference": {
                            "jurisdiction": "US",
                            "doc_number": f"1234{i}",
                            "kind": "A1",
                        },
                        "invention_title": [{"text": f"Patent {i}"}],
                    },
                }
                for i in range(20)
            ],
        }

        mock_httpx_client = AsyncMock()
        mock_httpx_client.get.return_value = mock_response

        with patch("httpx.AsyncClient") as mock_async_client:
            mock_async_client.return_value.__aenter__.return_value = mock_httpx_client

            with patch("src.config.Config") as mock_config:
                mock_config.LENS_API_KEY = "test-api-key"

                result = await search_lens_patents(
                    mock_client, query="test", limit=5, settings=None
                )

        # 应该只返回 5 条（受 limit 限制）
        assert len(result) == 5
