"""测试 patent_search.utils 模块"""

import pytest

from src.patent_search.utils import title_fingerprint, extract_patent_number
from src.patent_search.utils import normalize_whitespace, norm_platform


class TestTitleFingerprint:
    """测试 title_fingerprint 函数"""

    def test_title_fingerprint_basic(self) -> None:
        """测试基本标题指纹生成"""
        result = title_fingerprint("Machine Learning for Image Processing")
        assert result == "machinelearningforimageprocessing"

    def test_title_fingerprint_with_punctuation(self) -> None:
        """测试包含标点符号的标题"""
        result = title_fingerprint("AI-Powered: A New Approach!")
        assert result == "aipoweredanewapproach"

    def test_title_fingerprint_with_numbers(self) -> None:
        """测试包含数字的标题"""
        result = title_fingerprint("Method 2024 for 5G Networks")
        assert result == "method2024for5gnetworks"

    def test_title_fingerprint_with_special_chars(self) -> None:
        """测试包含特殊字符的标题"""
        result = title_fingerprint("专利方法@#$%^&*()测试")
        assert result == "专利方法测试"

    def test_title_fingerprint_with_unicode(self) -> None:
        """测试包含 Unicode 字符的标题"""
        result = title_fingerprint("深度学习在图像处理中的应用")
        assert result == "深度学习在图像处理中的应用"

    def test_title_fingerprint_with_mixed_case(self) -> None:
        """测试大小写混合"""
        result = title_fingerprint("DeEp LeArNiNg SyStEm")
        assert result == "deeplearningsystem"

    def test_title_fingerprint_with_spaces(self) -> None:
        """测试包含多个空格"""
        result = title_fingerprint("Machine   Learning    Deep")
        assert result == "machinelearningdeep"

    def test_title_fingerprint_with_underscores(self) -> None:
        """测试包含下划线 - 下划线是 \w 的一部分，不会被移除"""
        result = title_fingerprint("machine_learning_deep_neural")
        assert result == "machine_learning_deep_neural"

    def test_title_fingerprint_empty_string(self) -> None:
        """测试空字符串"""
        result = title_fingerprint("")
        assert result == ""

    def test_title_fingerprint_none(self) -> None:
        """测试 None 输入"""
        result = title_fingerprint(None)
        assert result == ""

    def test_title_functuation_only_punctuation(self) -> None:
        """测试仅包含标点符号"""
        result = title_fingerprint("!@#$%^&*()")
        assert result == ""


class TestExtractPatentNumber:
    """测试 extract_patent_number 函数"""

    def test_extract_patent_number_valid_url(self) -> None:
        """测试从有效 URL 提取专利号"""
        url = "https://patents.google.com/patent/US1234567/en"
        result = extract_patent_number(url)
        assert result == "US1234567"

    def test_extract_patent_number_with_different_format(self) -> None:
        """测试不同格式的专利 URL"""
        url = "https://patents.google.com/patent/CN102345678A/zh"
        result = extract_patent_number(url)
        assert result == "CN102345678A"

    def test_extract_patent_number_with_ep_patent(self) -> None:
        """测试欧洲专利"""
        url = "https://patents.google.com/patent/EP3456789A1/en"
        result = extract_patent_number(url)
        assert result == "EP3456789A1"

    def test_extract_patent_number_with_wo_patent(self) -> None:
        """测试 WO (PCT) 专利"""
        url = "https://patents.google.com/patent/WO2023123456A1/en"
        result = extract_patent_number(url)
        assert result == "WO2023123456A1"

    def test_extract_patent_number_without_path(self) -> None:
        """测试没有专利路径的 URL"""
        url = "https://patents.google.com/"
        result = extract_patent_number(url)
        assert result == ""

    def test_extract_patent_number_invalid_url(self) -> None:
        """测试无效 URL"""
        url = "https://example.com/something/else"
        result = extract_patent_number(url)
        assert result == ""

    def test_extract_patent_number_empty_string(self) -> None:
        """测试空字符串"""
        result = extract_patent_number("")
        assert result == ""

    def test_extract_patent_number_none(self) -> None:
        """测试 None 输入"""
        result = extract_patent_number(None)
        assert result == ""

    def test_extract_patent_number_with_query_params(self) -> None:
        """测试带查询参数的 URL"""
        url = "https://patents.google.com/patent/US1234567/en?oq=US1234567"
        result = extract_patent_number(url)
        assert result == "US1234567"

    def test_extract_patent_number_with_fragment(self) -> None:
        """测试带片段的 URL"""
        url = "https://patents.google.com/patent/US1234567/en#section"
        result = extract_patent_number(url)
        assert result == "US1234567"

    def test_extract_patent_number_with_jp_patent(self) -> None:
        """测试日本专利"""
        url = "https://patents.google.com/patent/JP2023123456A/en"
        result = extract_patent_number(url)
        assert result == "JP2023123456A"

    def test_extract_patent_number_with_kr_patent(self) -> None:
        """测试韩国专利"""
        url = "https://patents.google.com/patent/KR1020230001234/en"
        result = extract_patent_number(url)
        assert result == "KR1020230001234"


class TestReExportedFunctions:
    """测试从 common.utils 重新导出的函数"""

    def test_normalize_whitespace_available(self) -> None:
        """测试 normalize_whitespace 函数可用"""
        assert callable(normalize_whitespace)

    def test_norm_platform_available(self) -> None:
        """测试 norm_platform 函数可用"""
        assert callable(norm_platform)


class TestModuleExports:
    """测试模块导出"""

    def test_module_exports(self) -> None:
        """测试模块正确导出所有函数"""
        from src.patent_search import utils

        assert hasattr(utils, "normalize_whitespace")
        assert hasattr(utils, "norm_platform")
        assert hasattr(utils, "title_fingerprint")
        assert hasattr(utils, "extract_patent_number")

    def test_module_all(self) -> None:
        """测试 __all__ 定义正确"""
        from src.patent_search.utils import __all__

        assert "normalize_whitespace" in __all__
        assert "norm_platform" in __all__
        assert "title_fingerprint" in __all__
        assert "extract_patent_number" in __all__
