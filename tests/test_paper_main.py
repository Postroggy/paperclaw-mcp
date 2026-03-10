"""测试 paper_search.__main__ 模块"""

import pytest

from src.paper_search.__main__ import _parse_args


class TestParseArgs:
    """测试 _parse_args 函数"""

    def test_parse_args_with_query(self) -> None:
        """测试解析包含查询的参数"""
        args = _parse_args(["-q", "machine learning"])
        assert args.query == "machine learning"
        assert args.platforms == "arXiv"

    def test_parse_args_with_long_query(self) -> None:
        """测试使用 --query 参数"""
        args = _parse_args(["--query", "deep learning transformers"])
        assert args.query == "deep learning transformers"

    def test_parse_args_with_custom_platforms(self) -> None:
        """测试自定义平台列表"""
        args = _parse_args(["-q", "test", "--platforms", "arXiv,OpenAlex,PubMed"])
        assert args.query == "test"
        assert args.platforms == "arXiv,OpenAlex,PubMed"

    def test_parse_args_with_single_platform(self) -> None:
        """测试单个平台"""
        args = _parse_args(["-q", "test", "--platforms", "PubMed"])
        assert args.platforms == "PubMed"

    def test_parse_args_empty_platforms(self) -> None:
        """测试空平台字符串"""
        args = _parse_args(["-q", "test", "--platforms", ""])
        assert args.platforms == ""

    def test_parse_args_missing_query(self) -> None:
        """测试缺少必需的查询参数"""
        with pytest.raises(SystemExit):
            _parse_args([])

    def test_parse_args_with_spaces_in_platforms(self) -> None:
        """测试平台名称包含空格"""
        args = _parse_args(["-q", "test", "--platforms", "arXiv, OpenAlex , PubMed"])
        assert args.platforms == "arXiv, OpenAlex , PubMed"


class TestMainModuleStructure:
    """测试 main 模块结构"""

    def test_main_function_exists(self) -> None:
        """测试 main 函数存在"""
        from src.paper_search.__main__ import main
        assert callable(main)

    def test_main_function_signature(self) -> None:
        """测试 main 函数签名正确"""
        import inspect
        from src.paper_search.__main__ import main
        sig = inspect.signature(main)
        # 接受 argv 参数
        assert "argv" in sig.parameters
        # argv 可以是 None
        param = sig.parameters["argv"]
        assert param.annotation == "list[str] | None"

    def test_search_papers_import(self) -> None:
        """测试 search_papers 导入"""
        from src.paper_search.__main__ import search_papers
        assert callable(search_papers)
