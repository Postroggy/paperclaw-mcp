"""测试 src.config 模块"""

import os
import pytest
import logging

from src.config import Config


class TestConfigAttributes:
    """测试 Config 类的属性存在性和类型"""

    def test_serpapi_server_exists(self) -> None:
        """测试 SerpAPI 服务器存在"""
        assert hasattr(Config, "SERPAPI_SERVER")
        assert isinstance(Config.SERPAPI_SERVER, str)

    def test_serper_server_exists(self) -> None:
        """测试 Serper 服务器存在"""
        assert hasattr(Config, "SERPER_SERVER")
        assert isinstance(Config.SERPER_SERVER, str)

    def test_firecrawl_server_exists(self) -> None:
        """测试 FireCrawl 服务器存在"""
        assert hasattr(Config, "FIRECRAWL_SERVER")
        assert isinstance(Config.FIRECRAWL_SERVER, str)

    def test_firecrawl_timeout_exists(self) -> None:
        """测试 FireCrawl 超时存在"""
        assert hasattr(Config, "FIRECRAWL_TIMEOUT")
        assert isinstance(Config.FIRECRAWL_TIMEOUT, int)
        assert Config.FIRECRAWL_TIMEOUT > 0

    def test_host_exists(self) -> None:
        """测试主机存在"""
        assert hasattr(Config, "HOST")
        assert isinstance(Config.HOST, str)

    def test_port_exists(self) -> None:
        """测试端口存在"""
        assert hasattr(Config, "PORT")
        assert isinstance(Config.PORT, int)
        assert 0 < Config.PORT < 65536

    def test_debug_exists(self) -> None:
        """测试调试模式存在"""
        assert hasattr(Config, "DEBUG")
        assert isinstance(Config.DEBUG, bool)

    def test_log_level_exists(self) -> None:
        """测试日志级别存在"""
        assert hasattr(Config, "LOG_LEVEL")
        assert isinstance(Config.LOG_LEVEL, str)

    def test_search_enable_exists(self) -> None:
        """测试搜索引擎存在"""
        assert hasattr(Config, "SEARCH_ENABLE")
        assert Config.SEARCH_ENABLE in ["SERPAPI", "SERPER"]


class TestConfigPatentSearch:
    """测试专利搜索配置"""

    def test_patent_search_enabled_exists(self) -> None:
        """测试专利搜索启用状态存在"""
        assert hasattr(Config, "PATENTSEARCH_ENABLED")
        assert isinstance(Config.PATENTSEARCH_ENABLED, bool)

    def test_patent_search_platform_limits_exists(self) -> None:
        """测试平台限制存在"""
        assert hasattr(Config, "PATENTSEARCH_PLATFORM_LIMITS")
        assert isinstance(Config.PATENTSEARCH_PLATFORM_LIMITS, str)

    def test_patent_search_final_limit_exists(self) -> None:
        """测试返回限制存在"""
        assert hasattr(Config, "PATENTSEARCH_FINAL_LIMIT")
        assert isinstance(Config.PATENTSEARCH_FINAL_LIMIT, int)

    def test_patent_search_summary_enabled_exists(self) -> None:
        """测试摘要启用状态存在"""
        assert hasattr(Config, "PATENTSEARCH_SUMMARY_ENABLED")
        assert isinstance(Config.PATENTSEARCH_SUMMARY_ENABLED, bool)

    def test_patent_search_rerank_enabled_exists(self) -> None:
        """测试重排序启用状态存在"""
        assert hasattr(Config, "PATENTSEARCH_RERANK_ENABLED")
        assert isinstance(Config.PATENTSEARCH_RERANK_ENABLED, bool)


class TestConfigCache:
    """测试缓存配置"""

    def test_stable_engine_exists(self) -> None:
        """测试稳定引擎存在"""
        assert hasattr(Config, "STABLE_ENGINE")
        assert isinstance(Config.STABLE_ENGINE, list)

    def test_stable_cache_maxsize_exists(self) -> None:
        """测试稳定缓存大小存在"""
        assert hasattr(Config, "STABLE_CACHE_MAXSIZE")
        assert isinstance(Config.STABLE_CACHE_MAXSIZE, int)

    def test_stable_cache_ttl_exists(self) -> None:
        """测试稳定缓存 TTL 存在"""
        assert hasattr(Config, "STABLE_CACHE_TTL")
        assert isinstance(Config.STABLE_CACHE_TTL, int)

    def test_realtime_cache_maxsize_exists(self) -> None:
        """测试实时缓存大小存在"""
        assert hasattr(Config, "REALTIME_CACHE_MAXSIZE")
        assert isinstance(Config.REALTIME_CACHE_MAXSIZE, int)

    def test_realtime_cache_ttl_exists(self) -> None:
        """测试实时缓存 TTL 存在"""
        assert hasattr(Config, "REALTIME_CACHE_TTL")
        assert isinstance(Config.REALTIME_CACHE_TTL, int)


class TestConfigValidate:
    """测试 Config.validate 方法"""

    def test_validate_returns_empty_list(self) -> None:
        """测试验证返回空列表（当前配置验证被禁用）"""
        errors = Config.validate()
        assert isinstance(errors, list)
        # 当前配置中验证代码被注释，所以应该返回空列表
        assert errors == []


class TestConfigMaskSensitiveValue:
    """测试 Config._mask_sensitive_value 方法"""

    def test_mask_sensitive_value_method_exists(self) -> None:
        """测试脱敏方法存在"""
        assert hasattr(Config, "_mask_sensitive_value")
        assert callable(Config._mask_sensitive_value)

    def test_mask_api_key(self) -> None:
        """测试 API_KEY 脱敏"""
        api_key = "sk-1234567890abcdef"
        result = Config._mask_sensitive_value("SERPAPI_API_KEY", api_key)
        assert result == "sk...ef"
        assert "1234567890abcd" not in result

    def test_mask_secret(self) -> None:
        """测试 SECRET 脱敏"""
        secret = "my_secret_password_123"
        result = Config._mask_sensitive_value("DB_SECRET", secret)
        assert result == "my...23"
        assert "secret_password" not in result

    def test_mask_password(self) -> None:
        """测试 PASSWORD 脱敏"""
        password = "admin123456"
        result = Config._mask_sensitive_value("ADMIN_PASSWORD", password)
        assert result == "ad...56"
        assert "min1234" not in result

    def test_mask_token(self) -> None:
        """测试 TOKEN 脱敏"""
        token = "bearer_token_xyz_abc"
        result = Config._mask_sensitive_value("ACCESS_TOKEN", token)
        assert result == "be...bc"
        assert "arer_token_xyz_a" not in result

    def test_mask_short_sensitive_value(self) -> None:
        """测试短敏感值脱敏（≤4位）"""
        short_key = "abcd"
        result = Config._mask_sensitive_value("API_KEY", short_key)
        # 短值应该显示前2位...后2位
        assert result == "ab...cd"

    def test_mask_very_short_sensitive_value(self) -> None:
        """测试极短敏感值脱敏（<4位）"""
        very_short = "ab"
        result = Config._mask_sensitive_value("API_KEY", very_short)
        assert result == "ab...ab"

    def test_non_sensitive_field_unchanged(self) -> None:
        """测试非敏感字段保持原样"""
        value = "https://api.example.com"
        result = Config._mask_sensitive_value("API_SERVER", value)
        assert result == value

    def test_non_sensitive_field_with_string_value(self) -> None:
        """测试非敏感字段字符串值保持原样"""
        value = "SERPAPI"
        result = Config._mask_sensitive_value("SEARCH_ENABLE", value)
        assert result == value

    def test_non_sensitive_numeric_value(self) -> None:
        """测试非敏感数值保持原样"""
        value = 8000
        result = Config._mask_sensitive_value("PORT", value)
        assert result == "8000"

    def test_non_sensitive_boolean_value(self) -> None:
        """测试非敏感布尔值保持原样"""
        result_true = Config._mask_sensitive_value("DEBUG", True)
        assert result_true == "True"

        result_false = Config._mask_sensitive_value("DEBUG", False)
        assert result_false == "False"

    def test_case_insensitive_keyword_detection(self) -> None:
        """测试关键词检测不区分大小写"""
        value = "secret123"
        # 小写
        result_lower = Config._mask_sensitive_value("api_key", value)
        assert "secret123" not in result_lower

        # 混合
        result_mixed = Config._mask_sensitive_value("Api_Key", value)
        assert "secret123" not in result_mixed

        # 大写
        result_upper = Config._mask_sensitive_value("API_KEY", value)
        assert "secret123" not in result_upper


class TestConfigShow:
    """测试 Config.show 方法"""

    def test_show_method_exists(self) -> None:
        """测试 show 方法存在"""
        assert hasattr(Config, "show")
        assert callable(Config.show)

    def test_show_method_callable(self) -> None:
        """测试 show 方法可以调用"""
        # Config.show() 使用 loguru logger，不使用标准 logging
        # 所以我们只验证它可以被调用而不抛出异常
        try:
            Config.show()
        except Exception as e:
            pytest.fail(f"Config.show() raised an exception: {e}")


class TestConfigEnvOverrides:
    """测试环境变量覆盖"""

    def test_serpapi_server_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量读取 SerpAPI 服务器"""
        monkeypatch.setenv("SERPAPI_SERVER", "https://custom.serpapi.com")
        # 重新导入以应用新的环境变量
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.SERPAPI_SERVER == "https://custom.serpapi.com"

    def test_host_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量读取主机"""
        monkeypatch.setenv("HOST", "127.0.0.1")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.HOST == "127.0.0.1"

    def test_port_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量读取端口"""
        monkeypatch.setenv("PORT", "9000")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.PORT == 9000

    def test_debug_true_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量启用调试"""
        monkeypatch.setenv("DEBUG", "true")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.DEBUG is True

    def test_debug_false_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量禁用调试"""
        monkeypatch.setenv("DEBUG", "False")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.DEBUG is False

    def test_log_level_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量读取日志级别"""
        monkeypatch.setenv("LOG_LEVEL", "DEBUG")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.LOG_LEVEL == "DEBUG"

    def test_stable_engine_multiple_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量读取多个稳定引擎"""
        monkeypatch.setenv("STABLE_ENGINE", "google,bing,duckduckgo")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.STABLE_ENGINE == ["google", "bing", "duckduckgo"]

    def test_patent_search_disabled_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量禁用专利搜索"""
        monkeypatch.setenv("PATENTSEARCH_ENABLED", "False")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.PATENTSEARCH_ENABLED is False

    def test_patent_search_final_limit_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量读取专利搜索限制"""
        monkeypatch.setenv("PATENTSEARCH_FINAL_LIMIT", "20")
        import importlib
        import src.config
        importlib.reload(src.config)
        from src.config import Config as ConfigReloaded
        assert ConfigReloaded.PATENTSEARCH_FINAL_LIMIT == 20
