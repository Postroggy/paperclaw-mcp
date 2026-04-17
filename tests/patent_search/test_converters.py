"""专利转换模块测试"""
import pytest
from src.patent_search.models import Patent


def test_convert_google_patents_platform_name():
    """测试 GooglePatents 平台名称转换为 google_patents"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Test Patent",
        abstract="Test Abstract",
        patent_number="US12345",
        url="https://example.com/patent/123",
        source_platform="GooglePatents",
    )

    result = patent_to_v2_format(patent)

    assert result["source_platform"] == "google_patents"
    assert result["title"] == "Test Patent"
    assert result["abstract"] == "Test Abstract"


def test_convert_lens_platform_name():
    """测试 LENS 平台名称转换为 lens"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="LENS Patent",
        abstract="LENS Abstract",
        patent_number="EP67890",
        url="https://lens.org/patent/67890",
        source_platform="LENS",
    )

    result = patent_to_v2_format(patent)

    assert result["source_platform"] == "lens"
    assert result["patent_number"] == "EP67890"


def test_convert_unknown_platform_keep_original():
    """测试未知平台名称保持原样"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Unknown Platform Patent",
        abstract="Unknown Platform Abstract",
        patent_number="CN99999",
        url="https://unknown.com/patent/99999",
        source_platform="UnknownPlatform",
    )

    result = patent_to_v2_format(patent)

    # 未知平台应保持原样
    assert result["source_platform"] == "UnknownPlatform"
    assert result["patent_number"] == "CN99999"


def test_convert_full_field_mapping():
    """测试完整字段映射（v2 API 需要的 9 个字段）"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Complete Patent",
        abstract="Complete Abstract",
        patent_number="US11111",
        url="https://example.com/patent/11111",
        assignee="Example Corp",
        filing_date="2020-01-01",
        publication_date="2021-01-01",
        agent_remark="AI analysis summary",
        source_platform="GooglePatents",
    )

    result = patent_to_v2_format(patent)

    # 验证 v2 API 需要的 9 个字段
    assert result["title"] == "Complete Patent"
    assert result["abstract"] == "Complete Abstract"
    assert result["url"] == "https://example.com/patent/11111"
    assert result["patent_number"] == "US11111"
    assert result["assignee"] == "Example Corp"
    assert result["filing_date"] == "2020-01-01"
    assert result["publication_date"] == "2021-01-01"
    assert result["agent_remark"] == "AI analysis summary"
    assert result["source_platform"] == "google_patents"

    # 验证不包含额外字段
    assert len(result) == 9
    assert set(result.keys()) == {
        "title",
        "abstract",
        "url",
        "patent_number",
        "assignee",
        "filing_date",
        "publication_date",
        "agent_remark",
        "source_platform",
    }


def test_convert_missing_fields_default_to_empty_string():
    """测试缺失字段默认为空字符串"""
    from src.patent_search.converters import patent_to_v2_format

    # 仅提供必需字段，其他使用默认值
    patent = Patent(
        title="Minimal Patent",
        abstract="Minimal Abstract",
        patent_number="US22222",
        url="https://example.com/patent/22222",
        source_platform="GooglePatents",
    )

    result = patent_to_v2_format(patent)

    # 验证必需字段
    assert result["title"] == "Minimal Patent"
    assert result["abstract"] == "Minimal Abstract"
    assert result["patent_number"] == "US22222"
    assert result["url"] == "https://example.com/patent/22222"
    assert result["source_platform"] == "google_patents"

    # 验证可选字段默认为空字符串
    assert result["assignee"] == ""
    assert result["filing_date"] == ""
    assert result["publication_date"] == ""
    assert result["agent_remark"] == ""

    # 验证字段数量正确
    assert len(result) == 9


def test_convert_patents_to_v2_with_empty_list():
    """测试批量转换空列表"""
    from src.patent_search.converters import convert_patents_to_v2

    result = convert_patents_to_v2([])

    assert result == []


def test_convert_patents_to_v2_with_multiple_patents():
    """测试批量转换多个专利"""
    from src.patent_search.converters import convert_patents_to_v2

    patents = [
        Patent(
            title="Patent 1",
            abstract="Abstract 1",
            patent_number="US10001",
            url="https://example.com/1",
            source_platform="GooglePatents",
        ),
        Patent(
            title="Patent 2",
            abstract="Abstract 2",
            patent_number="US10002",
            url="https://example.com/2",
            source_platform="LENS",
        ),
    ]

    result = convert_patents_to_v2(patents)

    assert len(result) == 2
    assert result[0]["title"] == "Patent 1"
    assert result[0]["source_platform"] == "google_patents"
    assert result[1]["title"] == "Patent 2"
    assert result[1]["source_platform"] == "lens"


def test_convert_patents_to_v2_with_error_handling():
    """测试批量转换时的容错处理"""
    from src.patent_search.converters import convert_patents_to_v2

    patents = [
        Patent(
            title="Valid Patent",
            abstract="Valid Abstract",
            patent_number="US20001",
            url="https://example.com/valid",
            source_platform="GooglePatents",
        ),
        None,  # 模拟无效数据
        Patent(
            title="Another Valid Patent",
            abstract="Another Abstract",
            patent_number="US20002",
            url="https://example.com/another",
            source_platform="LENS",
        ),
    ]

    result = convert_patents_to_v2(patents)

    # 应跳过 None，返回 2 个有效结果
    assert len(result) == 2
    assert result[0]["title"] == "Valid Patent"
    assert result[1]["title"] == "Another Valid Patent"
