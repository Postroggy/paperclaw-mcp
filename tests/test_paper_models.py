"""测试 paper_search/models.py 模块"""
from src.paper_search.models import Paper


class TestPaper:
    """测试 Paper 数据模型"""

    def test_paper_creation(self) -> None:
        """测试创建 Paper 对象"""
        paper = Paper(
            title="Test Paper",
            abstract="Test Abstract",
            url="https://example.com/paper",
            doi="10.1234/test",
            authors="Author One",
            pdf_url="https://example.com/paper.pdf",
            oa_paper_url="https://example.com/open.pdf",
            agent_remark="Test remark",
            source_platform="TestPlatform",
        )

        assert paper.title == "Test Paper"
        assert paper.abstract == "Test Abstract"
        assert paper.url == "https://example.com/paper"
        assert paper.doi == "10.1234/test"
        assert paper.authors == "Author One"
        assert paper.pdf_url == "https://example.com/paper.pdf"
        assert paper.oa_paper_url == "https://example.com/open.pdf"
        assert paper.agent_remark == "Test remark"
        assert paper.source_platform == "TestPlatform"

    def test_paper_defaults(self) -> None:
        """测试默认值"""
        paper = Paper(
            title="Test",
            abstract="",
            url="",
            doi="",
            authors="",
            source_platform="",
        )

        assert paper.pdf_url == ""
        assert paper.oa_paper_url == ""
        assert paper.agent_remark == ""
        assert paper.source_platform == ""

    def test_paper_to_dict(self) -> None:
        """测试 to_dict 方法"""
        paper = Paper(
            title="Test",
            abstract="Abstract",
            url="https://example.com",
            doi="10.123/test",
            authors="Author",
            source_platform="Test",
        )

        result = paper.to_dict()

        assert isinstance(result, dict)
        assert result["title"] == "Test"
        assert result["abstract"] == "Abstract"
        assert result["url"] == "https://example.com"
        assert result["doi"] == "10.123/test"
        assert result["authors"] == "Author"
