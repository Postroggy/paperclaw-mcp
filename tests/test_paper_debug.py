"""测试 paper_search.debug 模块"""

import os
import pytest
from unittest.mock import patch

from src.paper_search.debug import debug_enabled, debug


class TestDebugEnabled:
    """测试 debug_enabled 函数"""

    def test_debug_enabled_with_env_1(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 '1' 时启用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "1")
        assert debug_enabled() is True

    def test_debug_enabled_with_env_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'true' 时启用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "true")
        assert debug_enabled() is True

    def test_debug_enabled_with_env_TRUE(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'TRUE' 时启用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "TRUE")
        assert debug_enabled() is True

    def test_debug_enabled_with_env_yes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'yes' 时启用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "yes")
        assert debug_enabled() is True

    def test_debug_enabled_with_env_y(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'y' 时启用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "y")
        assert debug_enabled() is True

    def test_debug_enabled_with_env_on(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'on' 时启用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "on")
        assert debug_enabled() is True

    def test_debug_enabled_with_env_0(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 '0' 时禁用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "0")
        assert debug_enabled() is False

    def test_debug_enabled_with_env_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'false' 时禁用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "false")
        assert debug_enabled() is False

    def test_debug_enabled_with_env_no(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'no' 时禁用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "no")
        assert debug_enabled() is False

    def test_debug_enabled_with_env_off(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试环境变量为 'off' 时禁用调试"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "off")
        assert debug_enabled() is False

    def test_debug_enabled_with_whitespace(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试带空格的环境变量"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "  true  ")
        assert debug_enabled() is True

    def test_debug_enabled_with_mixed_case(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试混合大小写的环境变量"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "TrUe")
        assert debug_enabled() is True

    def test_debug_enabled_with_empty_string(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试空字符串"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "")
        assert debug_enabled() is False

    def test_debug_enabled_with_whitespace_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试仅包含空格的字符串"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "   ")
        assert debug_enabled() is False

    def test_debug_enabled_with_invalid_value(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试无效值"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "invalid")
        assert debug_enabled() is False

    def test_debug_enabled_without_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试没有设置环境变量"""
        monkeypatch.delenv("PAPERSEARCH_DEBUG", raising=False)
        assert debug_enabled() is False


class TestDebug:
    """测试 debug 函数"""

    def test_debug_prints_when_enabled(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试启用调试时打印消息"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "1")
        debug("test message")
        captured = capsys.readouterr()
        assert "[paper_search] test message" in captured.err

    def test_debug_no_output_when_disabled(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试禁用调试时不输出"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "0")
        debug("test message")
        captured = capsys.readouterr()
        assert "[paper_search]" not in captured.err

    def test_debug_with_empty_message(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试空消息"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "true")
        debug("")
        captured = capsys.readouterr()
        assert "[paper_search]" in captured.err

    def test_debug_with_special_characters(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试包含特殊字符的消息"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "yes")
        debug("Test: 中文测试 🚀")
        captured = capsys.readouterr()
        assert "中文测试 🚀" in captured.err

    def test_debug_with_newlines(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试包含换行符的消息"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "on")
        debug("line1\nline2")
        captured = capsys.readouterr()
        assert "line1" in captured.err
        assert "line2" in captured.err

    def test_debug_without_env_set(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试未设置环境变量"""
        monkeypatch.delenv("PAPERSEARCH_DEBUG", raising=False)
        debug("should not appear")
        captured = capsys.readouterr()
        assert "[paper_search]" not in captured.err

    def test_debug_writes_to_stderr(self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
        """测试输出到 stderr"""
        monkeypatch.setenv("PAPERSEARCH_DEBUG", "1")
        debug("stderr test")
        captured = capsys.readouterr()
        assert "[paper_search] stderr test" in captured.err
        assert "" == captured.out
