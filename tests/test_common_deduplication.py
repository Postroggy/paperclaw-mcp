"""测试 common/deduplication.py 模块"""
from dataclasses import dataclass, field

from src.common.deduplication import merge_unique, dedupe_by_unique_key


@dataclass
class MockItem:
    """模拟的可去重项目"""
    title: str
    abstract: str = ""
    url: str = ""
    doi: str = ""
    custom_field: str = ""


class TestMergeUnique:
    """测试 merge_unique 函数"""

    def test_merge_abstract(self) -> None:
        """测试合并摘要"""
        primary = MockItem(title="Test", abstract="", url="http://a.com")
        incoming = MockItem(title="Test", abstract="New abstract", url="")

        merge_unique(primary, incoming)

        assert primary.abstract == "New abstract"
        assert primary.url == "http://a.com"  # 原值保持不变

    def test_merge_url(self) -> None:
        """测试合并URL"""
        primary = MockItem(title="Test", abstract="Abs", url="")
        incoming = MockItem(title="Test", abstract="", url="http://new.com")

        merge_unique(primary, incoming)

        assert primary.url == "http://new.com"
        assert primary.abstract == "Abs"

    def test_merge_with_extra_fields(self) -> None:
        """测试合并额外字段"""
        primary = MockItem(title="Test", abstract="", url="", doi="")
        incoming = MockItem(title="Test", abstract="Abs", url="http://x.com", doi="10.123/test")

        merge_unique(primary, incoming, extra_fields=["doi", "custom_field"])

        assert primary.abstract == "Abs"
        assert primary.url == "http://x.com"
        assert primary.doi == "10.123/test"

    def test_merge_no_override(self) -> None:
        """测试不覆盖已有值"""
        primary = MockItem(title="Test", abstract="Primary", url="http://primary.com")
        incoming = MockItem(title="Test", abstract="Incoming", url="http://incoming.com")

        merge_unique(primary, incoming)

        assert primary.abstract == "Primary"
        assert primary.url == "http://primary.com"


class TestDedupeByUniqueKey:
    """测试 dedupe_by_unique_key 函数"""

    def test_no_duplicates(self) -> None:
        """测试无重复项"""
        items = [
            MockItem(title="A", abstract="Abs A", url="http://a.com"),
            MockItem(title="B", abstract="Abs B", url="http://b.com"),
            MockItem(title="C", abstract="Abs C", url="http://c.com"),
        ]

        result = dedupe_by_unique_key(
            items,
            primary_key_func=lambda x: x.url,
            secondary_key_func=lambda x: x.title.lower(),
        )

        assert len(result) == 3

    def test_duplicate_by_primary_key(self) -> None:
        """测试主键重复"""
        items = [
            MockItem(title="Test", abstract="", url="", doi="10.123/test"),
            MockItem(title="Test", abstract="Has abstract", url="http://test.com", doi="10.123/test"),
        ]

        result = dedupe_by_unique_key(
            items,
            primary_key_func=lambda x: x.doi,
            secondary_key_func=lambda x: x.title.lower(),
            merge_func=merge_unique,
        )

        assert len(result) == 1
        assert result[0].abstract == "Has abstract"

    def test_duplicate_by_secondary_key(self) -> None:
        """测试次键重复"""
        items = [
            MockItem(title="Test Paper", abstract="", url=""),
            MockItem(title="Test Paper", abstract="Full abstract", url="http://test.com"),
        ]

        result = dedupe_by_unique_key(
            items,
            primary_key_func=lambda x: x.doi,
            secondary_key_func=lambda x: x.title.lower(),
            merge_func=merge_unique,
        )

        assert len(result) == 1
        assert result[0].abstract == "Full abstract"

    def test_empty_list(self) -> None:
        """测试空列表"""
        result = dedupe_by_unique_key(
            [],
            primary_key_func=lambda x: x.doi,
            secondary_key_func=lambda x: x.title.lower(),
        )

        assert result == []

    def test_preserve_order(self) -> None:
        """测试保持顺序"""
        items = [
            MockItem(title="A", abstract="", url="http://a.com"),
            MockItem(title="B", abstract="", url="http://b.com"),
            MockItem(title="C", abstract="", url="http://c.com"),
        ]

        result = dedupe_by_unique_key(
            items,
            primary_key_func=lambda x: x.url,
            secondary_key_func=lambda x: x.title.lower(),
        )

        assert [i.title for i in result] == ["A", "B", "C"]

    def test_normalize_fields(self) -> None:
        """测试字段规范化"""
        items = [
            MockItem(title="  Test  Title  ", abstract="  Abstract  ", url="  http://test.com  "),
        ]

        result = dedupe_by_unique_key(
            items,
            primary_key_func=lambda x: x.url,
            secondary_key_func=lambda x: x.title,
        )

        assert result[0].title == "Test Title"
        assert result[0].abstract == "Abstract"
        assert result[0].url == "http://test.com"
