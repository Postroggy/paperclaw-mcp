"""测试 patent_search/models.py 模块"""
from src.patent_search.models import Patent


class TestPatent:
    """测试 Patent 数据模型"""

    def test_patent_creation(self) -> None:
        """测试创建 Patent 对象"""
        patent = Patent(
            title="Test Patent",
            abstract="Test Abstract",
            url="https://patents.example.com/12345",
            patent_number="US12345678",
            application_number="US20220123456",
            assignee="Tech Corp",
            inventors="Inventor One; Inventor Two",
            pdf_url="https://patents.example.com/12345.pdf",
            agent_remark="Test remark",
            source_platform="google_patents",
        )

        assert patent.title == "Test Patent"
        assert patent.abstract == "Test Abstract"
        assert patent.url == "https://patents.example.com/12345"
        assert patent.patent_number == "US12345678"
        assert patent.application_number == "US20220123456"
        assert patent.assignee == "Tech Corp"
        assert patent.inventors == "Inventor One; Inventor Two"
        assert patent.pdf_url == "https://patents.example.com/12345.pdf"
        assert patent.agent_remark == "Test remark"
        assert patent.source_platform == "google_patents"

    def test_patent_defaults(self) -> None:
        """测试默认值"""
        patent = Patent(
            title="Test",
            abstract="",
            url="",
            patent_number="",
            application_number="",
            assignee="",
            inventors="",
        )

        assert patent.pdf_url == ""
        assert patent.agent_remark == ""
        assert patent.source_platform == ""

    def test_patent_to_dict(self) -> None:
        """测试 to_dict 方法"""
        patent = Patent(
            title="Test Patent",
            abstract="Abstract",
            url="https://patents.example.com/123",
            patent_number="US123",
            application_number="US20230123",
            assignee="Corp",
            inventors="Inventor",
        )

        result = patent.to_dict()

        assert isinstance(result, dict)
        assert result["title"] == "Test Patent"
        assert result["abstract"] == "Abstract"
        assert result["patent_number"] == "US123"
        assert result["assignee"] == "Corp"
        assert result["inventors"] == "Inventor"
