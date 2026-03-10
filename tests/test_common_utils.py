"""测试 common/utils.py 模块"""
from src.common.utils import norm_platform


class TestNormPlatform:
    """测试 norm_platform 函数"""

    def test_norm_platform_lowercase(self) -> None:
        """测试转换为小写"""
        assert norm_platform("OpenAlex") == "openalex"

    def test_norm_platform_remove_special_chars(self) -> None:
        """测试移除特殊字符"""
        assert norm_platform("google-scholar") == "googlescholar"
        assert norm_platform("google_scholar") == "googlescholar"
        assert norm_platform("google.scholar") == "googlescholar"

    def test_norm_platform_combined(self) -> None:
        """测试组合操作"""
        assert norm_platform("Google-Scholar") == "googlescholar"
        assert norm_platform("Semantic_Scholar") == "semanticscholar"

    def test_norm_platform_empty(self) -> None:
        """测试空字符串"""
        assert norm_platform("") == ""

    def test_norm_platform_simple(self) -> None:
        """测试简单字符串"""
        assert norm_platform("google") == "google"

    def test_norm_platform_with_numbers(self) -> None:
        """测试包含数字"""
        assert norm_platform("Platform-123") == "platform123"
