"""测试 src/paper_search/config.py 模块"""
from pathlib import Path
from unittest.mock import patch

import pytest

from src.paper_search.config import Settings, DEFAULT_USER_AGENT


# ============================================================================
# Constants Tests
# ============================================================================


class TestConstants:
    """常量测试"""

    def test_default_user_agent(self) -> None:
        """测试默认 User-Agent"""
        assert DEFAULT_USER_AGENT == "PaperSearch/0.1"


# ============================================================================
# Settings Tests
# ============================================================================


class TestSettings:
    """Settings 数据类测试"""

    def test_settings_defaults(self) -> None:
        """测试默认值"""
        settings = Settings()

        assert settings.per_platform == 10
        assert settings.final_limit == 10
        assert settings.final_limit_max == 50
        assert settings.query_max_chars == 512
        assert settings.platforms_max == 10
        assert settings.contact_email == ""
        assert settings.tool_name == "papersearch"
        assert settings.ncbi_api_key == ""
        assert settings.semantic_api_key == ""
        assert settings.core_api_key == ""
        assert settings.unpaywall_email == ""
        assert settings.openalex_mailto == ""
        assert settings.crossref_mailto == ""
        assert settings.llm_base_url == ""
        assert settings.llm_api_key == ""
        assert settings.rank_model == ""
        assert settings.embed_model == ""
        assert settings.rerank_model == ""
        assert settings.summary_model == ""
        assert settings.llm_max_concurrency == 1
        assert settings.llm_max_retries == 5
        assert settings.llm_retry_base_delay == 1.0
        assert settings.llm_retry_max_delay == 30.0
        assert settings.rerank_timeout_s == 30.0
        assert settings.rerank_max_retries == 1
        assert settings.rerank_max_doc_chars == 2000
        assert settings.summary_enabled is True
        assert settings.summary_max_concurrency == 1
        assert settings.summary_batch_size == 1
        assert settings.summary_max_papers == 10
        assert settings.summary_abstract_max_chars == 3000
        assert settings.oa_max_concurrency == 5
        assert settings.doi_enrich_enabled is True
        assert settings.doi_enrich_timeout_s == 5.0
        assert settings.doi_enrich_max_concurrency == 2
        assert settings.storage_dir == Path("storage")
        assert settings.pdf_dirname == "pdfs"
        assert settings.internal_pdf_url_template == "/rootAgent/api/download_paper?doi={doi}"
        assert settings.internal_pdf_url_no_doi_template == "/rootAgent/api/download_paper?title_hash={title_hash}"

    def test_settings_custom_values(self) -> None:
        """测试自定义值"""
        settings = Settings(
            per_platform=20,
            final_limit=15,
            contact_email="test@example.com",
            llm_base_url="http://localhost:8000",
            llm_api_key="sk-test",
            rerank_model="rerank-model",
        )

        assert settings.per_platform == 20
        assert settings.final_limit == 15
        assert settings.contact_email == "test@example.com"
        assert settings.llm_base_url == "http://localhost:8000"
        assert settings.llm_api_key == "sk-test"
        assert settings.rerank_model == "rerank-model"

    def test_settings_platform_limits(self) -> None:
        """测试平台限制配置"""
        settings = Settings(
            platform_limits={"arxiv": 5, "pubmed": 10}
        )

        assert settings.platform_limits == {"arxiv": 5, "pubmed": 10}

    def test_settings_infoxmed_fields(self) -> None:
        """测试 InfoXMed 字段"""
        settings = Settings(
            infoxmed_category=1,
            infoxmed_field="cs.AI",
            infoxmed_filter="openaccess",
            infoxmed_sort="date",
        )

        assert settings.infoxmed_category == 1
        assert settings.infoxmed_field == "cs.AI"
        assert settings.infoxmed_filter == "openaccess"
        assert settings.infoxmed_sort == "date"


class TestSettingsPdfDir:
    """Settings.pdf_dir 属性测试"""

    def test_pdf_dir_property(self) -> None:
        """测试 pdf_dir 属性"""
        settings = Settings(storage_dir=Path("/test/storage"))
        assert settings.pdf_dir == Path("/test/storage/pdfs")

    def test_pdf_dir_custom_dirname(self) -> None:
        """测试自定义 pdf 目录名"""
        settings = Settings(
            storage_dir=Path("/test/storage"),
            pdf_dirname="documents"
        )
        assert settings.pdf_dir == Path("/test/storage/documents")


class TestSettingsLimitForPlatform:
    """Settings.limit_for_platform 方法测试"""

    def test_limit_for_platform_default(self) -> None:
        """测试默认平台限制"""
        settings = Settings(per_platform=10)

        assert settings.limit_for_platform("arxiv") == 10
        assert settings.limit_for_platform("unknown") == 10

    def test_limit_for_platform_with_override(self) -> None:
        """测试平台覆盖"""
        settings = Settings(
            per_platform=10,
            platform_limits={"arxiv": 5, "pubmed": 15}
        )

        assert settings.limit_for_platform("arxiv") == 5
        assert settings.limit_for_platform("pubmed") == 15
        assert settings.limit_for_platform("unknown") == 10

    def test_limit_for_platform_normalizes_name(self) -> None:
        """测试平台名称规范化"""
        settings = Settings(
            per_platform=10,
            platform_limits={"arxiv": 5, "semanticscholar": 8}
        )

        # Should normalize and match
        assert settings.limit_for_platform("ArXiv") == 5
        assert settings.limit_for_platform("SemanticScholar") == 8
        assert settings.limit_for_platform("semanticscholar") == 8

    def test_limit_for_platform_zero_per_platform(self) -> None:
        """测试 per_platform 为 0 时限制为 1"""
        settings = Settings(per_platform=0)

        assert settings.limit_for_platform("arxiv") == 1

    def test_limit_for_platform_negative_override(self) -> None:
        """测试负数覆盖值使用默认"""
        settings = Settings(
            per_platform=10,
            platform_limits={"arxiv": -5}
        )

        assert settings.limit_for_platform("arxiv") == 10


class TestSettingsFromEnv:
    """Settings.from_env 方法测试"""

    @patch.dict("os.environ", {
        "PAPERSEARCH_CONTACT_EMAIL": "test@example.com",
        "PAPERSEARCH_PER_PLATFORM_LIMIT": "20",
        "PAPERSEARCH_FINAL_LIMIT": "15",
        "PAPERSEARCH_STORAGE_DIR": "/tmp/papers",
    })
    def test_from_env_basic(self) -> None:
        """测试基本环境变量加载"""
        settings = Settings.from_env()

        assert settings.contact_email == "test@example.com"
        assert settings.per_platform == 20
        assert settings.final_limit == 15
        assert settings.storage_dir == Path("/tmp/papers")

    @patch.dict("os.environ", {
        "PAPERSEARCH_CONTACT_EMAILS": "email1@example.com, email2@example.com",
    })
    def test_from_env_contact_emails_fallback(self) -> None:
        """测试 CONTACT_EMAILS 回退"""
        settings = Settings.from_env()

        assert settings.contact_email == "email1@example.com"

    @patch.dict("os.environ", {
        "PAPERSEARCH_OPENALEX_MAILTO": "openalex@example.com",
        "PAPERSEARCH_CROSSREF_MAILTO": "crossref@example.com",
        "PAPERSEARCH_UNPAYWALL_EMAIL": "unpaywall@example.com",
    })
    def test_from_env_mailto_fields(self) -> None:
        """测试 mailto 字段"""
        settings = Settings.from_env()

        assert settings.openalex_mailto == "openalex@example.com"
        assert settings.crossref_mailto == "crossref@example.com"
        assert settings.unpaywall_email == "unpaywall@example.com"

    @patch.dict("os.environ", {
        "PAPERSEARCH_NCBI_API_KEY": "ncbi-key",
        "PAPERSEARCH_SEMANTICSCHOLAR_API_KEY": "semantic-key",
        "PAPERSEARCH_CORE_API_KEY": "core-key",
    })
    def test_from_env_api_keys(self) -> None:
        """测试 API 密钥"""
        settings = Settings.from_env()

        assert settings.ncbi_api_key == "ncbi-key"
        assert settings.semantic_api_key == "semantic-key"
        assert settings.core_api_key == "core-key"

    @patch.dict("os.environ", {
        "PAPERSEARCH_LLM_BASEURL": "http://localhost:8000",
        "PAPERSEARCH_LLM_APIKEY": "sk-test-key",
        "PAPERSEARCH_RANK_MODELNAME": "rank-model",
        "PAPERSEARCH_EMBED_MODELNAME": "embed-model",
        "PAPERSEARCH_RERANK_MODELNAME": "rerank-model",
        "PAPERSEARCH_SUMMARY_MODELNAME": "summary-model",
    })
    def test_from_env_llm_settings(self) -> None:
        """测试 LLM 设置"""
        settings = Settings.from_env()

        assert settings.llm_base_url == "http://localhost:8000"
        assert settings.llm_api_key == "sk-test-key"
        assert settings.rank_model == "rank-model"
        assert settings.embed_model == "embed-model"
        assert settings.rerank_model == "rerank-model"
        assert settings.summary_model == "summary-model"

    @patch.dict("os.environ", {
        "PAPERSEARCH_SUMMARY_ENABLED": "false",
        "PAPERSEARCH_SUMMARY_MAX_PAPERS": "5",
        "PAPERSEARCH_SUMMARY_BATCH_SIZE": "3",
    })
    def test_from_env_summary_settings(self) -> None:
        """测试摘要设置"""
        settings = Settings.from_env()

        assert settings.summary_enabled is False
        assert settings.summary_max_papers == 5
        assert settings.summary_batch_size == 3

    @patch.dict("os.environ", {
        "PAPERSEARCH_DOI_ENRICH_ENABLED": "false",
        "PAPERSEARCH_DOI_ENRICH_TIMEOUT_S": "10.0",
        "PAPERSEARCH_DOI_ENRICH_MAX_CONCURRENCY": "5",
    })
    def test_from_env_doi_enrich_settings(self) -> None:
        """测试 DOI 补全设置"""
        settings = Settings.from_env()

        assert settings.doi_enrich_enabled is False
        assert settings.doi_enrich_timeout_s == 10.0
        assert settings.doi_enrich_max_concurrency == 5

    @patch.dict("os.environ", {
        "PAPERSEARCH_PLATFORM_LIMITS": "arxiv=5,openalex=10,pubmed=15",
    })
    def test_from_env_platform_limits_compact(self) -> None:
        """测试紧凑格式的平台限制"""
        settings = Settings.from_env()

        assert settings.platform_limits["arxiv"] == 5
        assert settings.platform_limits["openalex"] == 10
        assert settings.platform_limits["pubmed"] == 15

    @patch.dict("os.environ", {
        "PAPERSEARCH_PLATFORM_LIMIT_OPENALEX": "20",
        "PAPERSEARCH_PLATFORM_LIMIT_SEMANTICSCHOLAR": "25",
    })
    def test_from_env_platform_limits_explicit(self) -> None:
        """测试显式平台限制"""
        settings = Settings.from_env()

        assert settings.platform_limits["openalex"] == 20
        assert settings.platform_limits["semanticscholar"] == 25

    @patch.dict("os.environ", {
        "PAPERSEARCH_PLATFORM_LIMITS": "arxiv=5,openalex=10",
        "PAPERSEARCH_PLATFORM_LIMIT_OPENALEX": "30",  # Higher priority
    })
    def test_from_env_platform_limits_priority(self) -> None:
        """测试显式限制优先级高于紧凑格式"""
        settings = Settings.from_env()

        # arxiv from compact format
        assert settings.platform_limits["arxiv"] == 5
        # openalex from explicit env var (higher priority)
        assert settings.platform_limits["openalex"] == 30

    @patch.dict("os.environ", {
        "PAPERSEARCH_FINAL_LIMIT": "0",
        "PAPERSEARCH_FINAL_LIMIT_MAX": "0",
    })
    def test_from_env_zero_limits_clamped(self) -> None:
        """测试零限制被钳位到最小值"""
        settings = Settings.from_env()

        assert settings.final_limit == 10  # clamped to default
        assert settings.final_limit_max == 50  # clamped to default

    @patch.dict("os.environ", {
        "PAPERSEARCH_FINAL_LIMIT": "100",
        "PAPERSEARCH_FINAL_LIMIT_MAX": "50",
    })
    def test_from_env_final_limit_capped_by_max(self) -> None:
        """测试 final_limit 被限制在 max 值"""
        settings = Settings.from_env()

        assert settings.final_limit == 50  # capped at final_limit_max
        assert settings.final_limit_max == 50

    @patch.dict("os.environ", {
        "PAPERSEARCH_INFOXMED_CATEGORY": "2",
        "PAPERSEARCH_INFOXMED_FIELD": "cs.AI",
        "PAPERSEARCH_INFOXMED_FILTER": "openaccess",
        "PAPERSEARCH_INFOXMED_SORT": "date",
    })
    def test_from_env_infoxmed_settings(self) -> None:
        """测试 InfoXMed 设置"""
        settings = Settings.from_env()

        assert settings.infoxmed_category == 2
        assert settings.infoxmed_field == "cs.AI"
        assert settings.infoxmed_filter == "openaccess"
        assert settings.infoxmed_sort == "date"

    @patch.dict("os.environ", {
        "PAPERSEARCH_INTERNAL_PDF_URL_TEMPLATE": "/api/pdf?doi={doi}",
        "PAPERSEARCH_INTERNAL_PDF_URL_NO_DOI_TEMPLATE": "/api/pdf?hash={title_hash}",
    })
    def test_from_env_internal_templates(self) -> None:
        """测试内部 URL 模板"""
        settings = Settings.from_env()

        assert settings.internal_pdf_url_template == "/api/pdf?doi={doi}"
        assert settings.internal_pdf_url_no_doi_template == "/api/pdf?hash={title_hash}"

    @patch.dict("os.environ", {}, clear=True)
    def test_from_env_empty_uses_defaults(self) -> None:
        """测试空环境变量使用默认值"""
        settings = Settings.from_env()

        assert settings.per_platform == 10
        assert settings.final_limit == 10
        assert settings.contact_email == ""
        assert settings.storage_dir == Path("storage")

    @patch.dict("os.environ", {
        "PAPERSEARCH_PLATFORM_LIMITS": "invalid=abc,platform=5",
    })
    def test_from_env_invalid_platform_limit_skipped(self) -> None:
        """测试无效平台限制被跳过"""
        settings = Settings.from_env()

        # "invalid=abc" should be skipped (not a valid int)
        assert "invalid" not in settings.platform_limits
        # "platform=5" should be included
        assert settings.platform_limits.get("platform") == 5

    @patch.dict("os.environ", {
        "PAPERSEARCH_RERANK_TIMEOUT_S": "0.01",
        "PAPERSEARCH_RERANK_MAX_RETRIES": "0",
        "PAPERSEARCH_RERANK_MAX_DOC_CHARS": "100",
    })
    def test_from_env_rerank_settings_clamped(self) -> None:
        """测试重排序设置被钳位到最小值"""
        settings = Settings.from_env()

        assert settings.rerank_timeout_s == 0.1  # min clamp
        assert settings.rerank_max_retries == 0  # allowed to be 0
        assert settings.rerank_max_doc_chars == 200  # clamped to min of 200

    @patch.dict("os.environ", {
        "PAPERSEARCH_LLM_MAX_CONCURRENCY": "5",
        "PAPERSEARCH_SUMMARY_MAX_CONCURRENCY": "3",
    })
    def test_from_env_concurrency_settings(self) -> None:
        """测试并发设置"""
        settings = Settings.from_env()

        assert settings.llm_max_concurrency == 5
        # summary_max_concurrency defaults to llm_max_concurrency
        assert settings.summary_max_concurrency == 3
