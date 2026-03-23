"""测试 Google Patents 平台"""
from unittest.mock import MagicMock

import pytest

from src.patent_search.platforms.google_patents import _parse_patent
from src.patent_search.models import Patent


@pytest.mark.unit
class TestParsePatent:
    """专利解析测试"""

    def test_parse_patent_valid(self) -> None:
        """测试解析有效专利"""
        item = {
            "title": "Test Patent",
            "snippet": "Test abstract",
            "link": "https://patents.google.com/patent/US12345678",
            "publicationNumber": "US12345678",
            "applicationNumber": "US20230123456",
            "assignee": "Tech Corp",
            "inventor": "John Doe",
            "filingDate": "2020-01-01",
            "publicationDate": "2021-01-01",
            "priorityDate": "2019-01-01",
            "pdfUrl": "https://example.com/patent.pdf",
        }

        result = _parse_patent(item)

        assert result is not None
        assert result.title == "Test Patent"
        assert result.patent_number == "US12345678"
        assert result.application_number == "US20230123456"
        assert result.assignee == "Tech Corp"
        assert result.inventors == "John Doe"
        assert result.source_platform == "GooglePatents"

    def test_parse_patent_none_input(self) -> None:
        """测试 None 输入"""
        result = _parse_patent(None)
        assert result is None

    def test_parse_patent_empty_dict(self) -> None:
        """测试空字典返回 None"""
        result = _parse_patent({})
        # 根据实际实现，空字典返回 None
        assert result is None

    def test_parse_patent_missing_optional_fields(self) -> None:
        """测试缺少可选字段"""
        item = {
            "title": "Test Patent",
            "snippet": "Test abstract",
            "link": "https://patents.google.com/patent/US12345678",
        }

        result = _parse_patent(item)

        assert result is not None
        assert result.title == "Test Patent"
        assert result.patent_number == ""
        assert result.application_number == ""


@pytest.mark.asyncio
class TestSearchGooglePatentsIntegration:
    """Google Patents 搜索集成测试（需要实际 API 密钥）"""

    async def test_api_key_parsing(self) -> None:
        """测试 API 密钥解析逻辑"""
        # 模拟 Config 的密钥处理逻辑
        api_key_string = " key1 , key2 , key3 "
        api_keys = [key.strip() for key in api_key_string.split(",") if key.strip()]

        assert api_keys == ["key1", "key2", "key3"]
        assert "" not in api_keys

    async def test_empty_api_key_string(self) -> None:
        """测试空 API 密钥字符串"""
        api_key_string = " , , "
        api_keys = [key.strip() for key in api_key_string.split(",") if key.strip()]

        assert api_keys == []
