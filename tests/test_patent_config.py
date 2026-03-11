"""测试 patent_search.config 模块"""

import os
import pytest

from src.patent_search.config import Settings


class TestSettingsDefaults:
    """测试 Settings 类的默认值"""

    def test_default_per_platform(self) -> None:
        """测试默认每平台限制"""
        settings = Settings()
        assert settings.per_platform == 10

    def test_default_final_limit(self) -> None:
        """测试默认最终限制"""
        settings = Settings()
        assert settings.final_limit == 10

    def test_default_final_limit_max(self) -> None:
        """测试默认最大最终限制"""
        settings = Settings()
        assert settings.final_limit_max == 50

    def test_default_platform_limits(self) -> None:
        """测试默认平台限制字典"""
        settings = Settings()
        assert settings.platform_limits == {}

    def test_default_llm_base_url(self) -> None:
        """测试默认 LLM 基础 URL"""
        settings = Settings()
        assert settings.llm_base_url == ""

    def test_default_llm_api_key(self) -> None:
        """测试默认 LLM API 密钥"""
        settings = Settings()
        assert settings.llm_api_key == ""

    def test_default_rerank_model(self) -> None:
        """测试默认重排序模型"""
        settings = Settings()
        assert settings.rerank_model == ""

    def test_default_summary_model(self) -> None:
        """测试默认摘要模型"""
        settings = Settings()
        assert settings.summary_model == ""

    def test_default_llm_max_concurrency(self) -> None:
        """测试默认 LLM 最大并发"""
        settings = Settings()
        assert settings.llm_max_concurrency == 1

    def test_default_llm_max_retries(self) -> None:
        """测试默认 LLM 最大重试"""
        settings = Settings()
        assert settings.llm_max_retries == 5

    def test_default_summary_enabled(self) -> None:
        """测试默认启用摘要"""
        settings = Settings()
        assert settings.summary_enabled is True

    def test_default_rerank_timeout_s(self) -> None:
        """测试默认重排序超时"""
        settings = Settings()
        assert settings.rerank_timeout_s == 30.0


class TestSettingsLimitForPlatform:
    """测试 limit_for_platform 方法"""

    def test_limit_for_platform_in_dict(self) -> None:
        """测试从字典中获取平台限制"""
        settings = Settings(platform_limits={"googlepatents": 15})
        result = settings.limit_for_platform("Google Patents")
        assert result == 15

    def test_limit_for_platform_not_in_dict(self) -> None:
        """测试平台不在字典中时使用默认值"""
        settings = Settings(per_platform=20)
        result = settings.limit_for_platform("unknown")
        assert result == 20

    def test_limit_for_platform_normalizes_name(self) -> None:
        """测试平台名称被规范化"""
        settings = Settings(platform_limits={"googlepatents": 25})
        result = settings.limit_for_platform("Google-Patents")
        assert result == 25

    def test_limit_for_platform_with_zero_limit(self) -> None:
        """测试零限制时返回默认值"""
        settings = Settings(platform_limits={"googlepatents": 0}, per_platform=20)
        result = settings.limit_for_platform("Google Patents")
        assert result == 20

    def test_limit_for_platform_with_negative_limit(self) -> None:
        """测试负限制时返回默认值"""
        settings = Settings(platform_limits={"googlepatents": -5}, per_platform=20)
        result = settings.limit_for_platform("Google Patents")
        assert result == 20

    def test_limit_for_platform_minimum_value(self) -> None:
        """测试最小返回值为 1"""
        settings = Settings(per_platform=0)
        result = settings.limit_for_platform("any")
        assert result == 1


class TestSettingsFromEnv:
    """测试 Settings.from_env 方法"""

    def test_from_env_default_values(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载默认值"""
        # 清除相关环境变量
        for key in list(os.environ.keys()):
            if key.startswith("PATENTSEARCH_"):
                monkeypatch.delenv(key, raising=False)

        settings = Settings.from_env()
        assert settings.per_platform == 10
        assert settings.final_limit == 50
        assert settings.final_limit_max == 50

    def test_from_env_platform_limits(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载平台限制"""
        monkeypatch.setenv("PATENTSEARCH_PLATFORM_LIMITS", "googlepatents=15,openalex=10")
        settings = Settings.from_env()
        assert settings.platform_limits == {"googlepatents": 15, "openalex": 10}

    def test_from_env_platform_limits_with_spaces(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试带空格的平台限制"""
        monkeypatch.setenv("PATENTSEARCH_PLATFORM_LIMITS", " googlepatents = 15 , openalex = 10 ")
        settings = Settings.from_env()
        assert settings.platform_limits == {"googlepatents": 15, "openalex": 10}

    def test_from_env_platform_limits_invalid_value(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试无效的平台限制值被忽略"""
        monkeypatch.setenv("PATENTSEARCH_PLATFORM_LIMITS", "googlepatents=abc,openalex=10")
        settings = Settings.from_env()
        assert "googlepatents" not in settings.platform_limits
        assert settings.platform_limits == {"openalex": 10}

    def test_from_env_platform_limits_empty_parts(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试空的部分被忽略"""
        monkeypatch.setenv("PATENTSEARCH_PLATFORM_LIMITS", ",,googlepatents=15,,")
        settings = Settings.from_env()
        assert settings.platform_limits == {"googlepatents": 15}

    def test_from_env_platform_limits_no_equals(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试没有等号的部分被忽略"""
        monkeypatch.setenv("PATENTSEARCH_PLATFORM_LIMITS", "googlepatents,openalex=10")
        settings = Settings.from_env()
        assert settings.platform_limits == {"openalex": 10}

    def test_from_env_explicit_googlepatents_limit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试显式的 Google Patents 限制"""
        monkeypatch.setenv("PATENTSEARCH_PLATFORM_LIMIT_GOOGLEPATENTS", "25")
        settings = Settings.from_env()
        assert settings.platform_limits == {"googlepatents": 25}

    def test_from_env_per_platform(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载每平台限制"""
        monkeypatch.setenv("PATENTSEARCH_PER_PLATFORM_LIMIT", "30")
        settings = Settings.from_env()
        assert settings.per_platform == 30

    def test_from_env_final_limit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载最终限制"""
        monkeypatch.setenv("PATENTSEARCH_FINAL_LIMIT", "25")
        settings = Settings.from_env()
        assert settings.final_limit == 25

    def test_from_env_final_limit_max(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载最大最终限制"""
        monkeypatch.setenv("PATENTSEARCH_FINAL_LIMIT_MAX", "100")
        settings = Settings.from_env()
        assert settings.final_limit_max == 100

    def test_from_env_llm_base_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载 LLM 基础 URL"""
        monkeypatch.setenv("PATENTSEARCH_LLM_BASEURL", "https://api.example.com")
        settings = Settings.from_env()
        assert settings.llm_base_url == "https://api.example.com"

    def test_from_env_llm_base_url_with_spaces(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试带空格的 LLM 基础 URL"""
        monkeypatch.setenv("PATENTSEARCH_LLM_BASEURL", "  https://api.example.com  ")
        settings = Settings.from_env()
        assert settings.llm_base_url == "https://api.example.com"

    def test_from_env_llm_api_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载 LLM API 密钥"""
        monkeypatch.setenv("PATENTSEARCH_LLM_APIKEY", "test-api-key")
        settings = Settings.from_env()
        assert settings.llm_api_key == "test-api-key"

    def test_from_env_rerank_model(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载重排序模型"""
        monkeypatch.setenv("PATENTSEARCH_RERANK_MODELNAME", "rerank-model")
        settings = Settings.from_env()
        assert settings.rerank_model == "rerank-model"

    def test_from_env_summary_model(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载摘要模型"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_MODELNAME", "summary-model")
        settings = Settings.from_env()
        assert settings.summary_model == "summary-model"

    def test_from_env_summary_enabled_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量启用摘要"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_ENABLED", "True")
        settings = Settings.from_env()
        assert settings.summary_enabled is True

    def test_from_env_summary_enabled_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量禁用摘要"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_ENABLED", "False")
        settings = Settings.from_env()
        assert settings.summary_enabled is False

    def test_from_env_llm_max_concurrency(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载 LLM 最大并发"""
        monkeypatch.setenv("PATENTSEARCH_LLM_MAX_CONCURRENCY", "5")
        settings = Settings.from_env()
        assert settings.llm_max_concurrency == 5

    def test_from_env_llm_max_retries(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载 LLM 最大重试"""
        monkeypatch.setenv("PATENTSEARCH_LLM_MAX_RETRIES", "10")
        settings = Settings.from_env()
        assert settings.llm_max_retries == 10

    def test_from_env_llm_retry_base_delay(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载重试基础延迟"""
        monkeypatch.setenv("PATENTSEARCH_LLM_RETRY_BASE_DELAY", "2.5")
        settings = Settings.from_env()
        assert settings.llm_retry_base_delay == 2.5

    def test_from_env_llm_retry_max_delay(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载重试最大延迟"""
        monkeypatch.setenv("PATENTSEARCH_LLM_RETRY_MAX_DELAY", "60.0")
        settings = Settings.from_env()
        assert settings.llm_retry_max_delay == 60.0

    def test_from_env_rerank_timeout_s(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载重排序超时"""
        monkeypatch.setenv("PATENTSEARCH_RERANK_TIMEOUT_S", "45.0")
        settings = Settings.from_env()
        assert settings.rerank_timeout_s == 45.0

    def test_from_env_rerank_timeout_s_minimum(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试重排序超时最小值"""
        monkeypatch.setenv("PATENTSEARCH_RERANK_TIMEOUT_S", "0.01")
        settings = Settings.from_env()
        assert settings.rerank_timeout_s == 0.1

    def test_from_env_rerank_max_retries(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载重排序最大重试"""
        monkeypatch.setenv("PATENTSEARCH_RERANK_MAX_RETRIES", "3")
        settings = Settings.from_env()
        assert settings.rerank_max_retries == 3

    def test_from_env_rerank_max_doc_chars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载重排序最大文档字符数"""
        monkeypatch.setenv("PATENTSEARCH_RERANK_MAX_DOC_CHARS", "5000")
        settings = Settings.from_env()
        assert settings.rerank_max_doc_chars == 5000

    def test_from_env_rerank_max_doc_chars_minimum(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试重排序最大文档字符数最小值"""
        monkeypatch.setenv("PATENTSEARCH_RERANK_MAX_DOC_CHARS", "100")
        settings = Settings.from_env()
        assert settings.rerank_max_doc_chars == 200

    def test_from_env_summary_max_patents(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载摘要最大专利数"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_MAX_PATENTS", "20")
        settings = Settings.from_env()
        assert settings.summary_max_patents == 20

    def test_from_env_summary_abstract_max_chars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载摘要最大字符数"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_ABSTRACT_MAX_CHARS", "5000")
        settings = Settings.from_env()
        assert settings.summary_abstract_max_chars == 5000

    def test_from_env_summary_max_concurrency(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载摘要最大并发"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_MAX_CONCURRENCY", "3")
        settings = Settings.from_env()
        assert settings.summary_max_concurrency == 3

    def test_from_env_summary_batch_size(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试从环境变量加载摘要批次大小"""
        monkeypatch.setenv("PATENTSEARCH_SUMMARY_BATCH_SIZE", "5")
        settings = Settings.from_env()
        assert settings.summary_batch_size == 5

    def test_from_env_summary_max_concurrency_defaults_to_llm(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """测试摘要最大并发默认使用 LLM 最大并发"""
        # 需要先清除 PATENTSEARCH_SUMMARY_MAX_CONCURRENCY
        monkeypatch.delenv("PATENTSEARCH_SUMMARY_MAX_CONCURRENCY", raising=False)
        monkeypatch.setenv("PATENTSEARCH_LLM_MAX_CONCURRENCY", "5")
        settings = Settings.from_env()
        assert settings.summary_max_concurrency == 5


class TestSettingsImmutability:
    """测试 Settings 的不可变性"""

    def test_settings_is_frozen(self) -> None:
        """测试 Settings 是冻结的 dataclass"""
        settings = Settings()
        with pytest.raises(Exception):  # FrozenInstanceError
            settings.per_platform = 30

    def test_settings_from_env_is_frozen(self) -> None:
        """测试 from_env 返回的 Settings 是冻结的"""
        settings = Settings.from_env()
        with pytest.raises(Exception):
            settings.final_limit = 20
