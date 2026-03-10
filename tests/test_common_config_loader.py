"""测试 common/config_loader.py 模块"""
import os
from pathlib import Path

from src.common.config_loader import (
    load_env_file,
    env_bool,
    env_int,
    env_float,
    maybe_env_int,
)


class TestLoadEnvFile:
    """测试 load_env_file 函数"""

    def test_load_env_file_basic(self, monkeypatch, tmp_path) -> None:
        """测试基本环境变量加载"""
        env_file = tmp_path / ".env"
        env_file.write_text("KEY1=value1\nKEY2=value2")

        # 清除可能存在的环境变量
        monkeypatch.delenv("KEY1", raising=False)
        monkeypatch.delenv("KEY2", raising=False)

        load_env_file(env_file)

        assert os.getenv("KEY1") == "value1"
        assert os.getenv("KEY2") == "value2"

    def test_load_env_file_with_quotes(self, monkeypatch, tmp_path) -> None:
        """测试带引号的值"""
        env_file = tmp_path / ".env"
        env_file.write_text('KEY1="quoted value"\nKEY2=\'single quoted\'')

        monkeypatch.delenv("KEY1", raising=False)
        monkeypatch.delenv("KEY2", raising=False)

        load_env_file(env_file)

        assert os.getenv("KEY1") == "quoted value"
        assert os.getenv("KEY2") == "single quoted"

    def test_load_env_file_with_comments(self, monkeypatch, tmp_path) -> None:
        """测试注释和空行"""
        env_file = tmp_path / ".env"
        env_file.write_text("""
# This is a comment
KEY1=value1

# Another comment
KEY2=value2
""")

        monkeypatch.delenv("KEY1", raising=False)
        monkeypatch.delenv("KEY2", raising=False)

        load_env_file(env_file)

        assert os.getenv("KEY1") == "value1"
        assert os.getenv("KEY2") == "value2"

    def test_load_env_file_with_spaces(self, monkeypatch, tmp_path) -> None:
        """测试带空格的键值对"""
        env_file = tmp_path / ".env"
        env_file.write_text("KEY1 = value1\n  KEY2  =  value2  ")

        monkeypatch.delenv("KEY1", raising=False)
        monkeypatch.delenv("KEY2", raising=False)

        load_env_file(env_file)

        assert os.getenv("KEY1") == "value1"
        assert os.getenv("KEY2") == "value2"

    def test_load_env_file_nonexistent(self) -> None:
        """测试不存在的文件"""
        # Should not raise error
        load_env_file("/nonexistent/path/.env")


class TestEnvBool:
    """测试 env_bool 函数"""

    def test_env_bool_true_values(self, monkeypatch) -> None:
        """测试真值"""
        for val in ["1", "true", "TRUE", "yes", "YES", "y", "Y", "on", "ON"]:
            monkeypatch.setenv("TEST_BOOL", val)
            assert env_bool("TEST_BOOL", False) is True

    def test_env_bool_false_values(self, monkeypatch) -> None:
        """测试假值"""
        for val in ["0", "false", "FALSE", "no", "NO", "n", "N", "off", "OFF"]:
            monkeypatch.setenv("TEST_BOOL", val)
            assert env_bool("TEST_BOOL", True) is False

    def test_env_bool_default(self, monkeypatch) -> None:
        """测试默认值"""
        monkeypatch.delenv("MISSING_BOOL", raising=False)
        assert env_bool("MISSING_BOOL", True) is True
        assert env_bool("MISSING_BOOL", False) is False

    def test_env_bool_invalid(self, monkeypatch) -> None:
        """测试无效值返回默认值"""
        monkeypatch.setenv("TEST_BOOL", "invalid")
        assert env_bool("TEST_BOOL", True) is True
        assert env_bool("TEST_BOOL", False) is False


class TestEnvInt:
    """测试 env_int 函数"""

    def test_env_int_valid(self, monkeypatch) -> None:
        """测试有效整数值"""
        monkeypatch.setenv("TEST_INT", "42")
        assert env_int("TEST_INT", 0) == 42

        monkeypatch.setenv("TEST_INT", "  -123  ")
        assert env_int("TEST_INT", 0) == -123

    def test_env_int_default(self, monkeypatch) -> None:
        """测试默认值"""
        monkeypatch.delenv("MISSING_INT", raising=False)
        assert env_int("MISSING_INT", 100) == 100

    def test_env_int_invalid(self, monkeypatch) -> None:
        """测试无效值返回默认值"""
        monkeypatch.setenv("TEST_INT", "not a number")
        assert env_int("TEST_INT", 999) == 999


class TestEnvFloat:
    """测试 env_float 函数"""

    def test_env_float_valid(self, monkeypatch) -> None:
        """测试有效浮点数值"""
        monkeypatch.setenv("TEST_FLOAT", "3.14")
        assert env_float("TEST_FLOAT", 0.0) == 3.14

        monkeypatch.setenv("TEST_FLOAT", "  -2.5  ")
        assert env_float("TEST_FLOAT", 0.0) == -2.5

    def test_env_float_default(self, monkeypatch) -> None:
        """测试默认值"""
        monkeypatch.delenv("MISSING_FLOAT", raising=False)
        assert env_float("MISSING_FLOAT", 1.5) == 1.5

    def test_env_float_invalid(self, monkeypatch) -> None:
        """测试无效值返回默认值"""
        monkeypatch.setenv("TEST_FLOAT", "not a number")
        assert env_float("TEST_FLOAT", 9.99) == 9.99


class TestMaybeEnvInt:
    """测试 maybe_env_int 函数"""

    def test_maybe_env_int_valid(self, monkeypatch) -> None:
        """测试有效值"""
        monkeypatch.setenv("TEST_INT", "42")
        assert maybe_env_int("TEST_INT") == 42

    def test_maybe_env_int_missing(self, monkeypatch) -> None:
        """测试不存在的键"""
        monkeypatch.delenv("MISSING_INT", raising=False)
        assert maybe_env_int("MISSING_INT") is None

    def test_maybe_env_int_invalid(self, monkeypatch) -> None:
        """测试无效值返回 None"""
        monkeypatch.setenv("TEST_INT", "not a number")
        assert maybe_env_int("TEST_INT") is None
