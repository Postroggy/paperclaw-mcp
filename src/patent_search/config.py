"""专利搜索配置模块"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# 复用 paper_search 的环境加载函数
from src.paper_search.config import load_env_file, _env_bool, _env_int


# 加载环境变量
load_env_file()


def _norm_platform(name: str) -> str:
    """规范化平台名称"""
    return "".join(ch for ch in (name or "").casefold() if ch.isalnum())


@dataclass(frozen=True)
class Settings:
    """Patent Search 配置"""
    # 平台限制
    per_platform: int = 20
    final_limit: int = 10
    final_limit_max: int = 50
    platform_limits: dict[str, int] = field(default_factory=dict)

    # LLM（复用 paper_search 配置）
    llm_base_url: str = ""
    llm_api_key: str = ""
    rerank_model: str = ""
    embed_model: str = ""
    summary_model: str = ""

    # LLM 运行控制
    llm_max_concurrency: int = 1
    llm_max_retries: int = 5
    llm_retry_base_delay: float = 1.0
    llm_retry_max_delay: float = 30.0

    # 重排序控制
    rerank_timeout_s: float = 30.0
    rerank_max_retries: int = 1
    rerank_max_doc_chars: int = 2000

    # 摘要控制
    summary_enabled: bool = True
    summary_max_concurrency: int = 1
    summary_batch_size: int = 1
    summary_max_patents: int = 10
    summary_abstract_max_chars: int = 3000

    @staticmethod
    def from_env() -> "Settings":
        """从环境变量加载配置"""
        # 平台限制
        platform_limits: dict[str, int] = {}

        raw_limits = (os.getenv("PATENTSEARCH_PLATFORM_LIMITS") or "").strip()
        if raw_limits:
            for part in raw_limits.split(","):
                part = part.strip()
                if not part or "=" not in part:
                    continue
                name, value = part.split("=", 1)
                name = _norm_platform(name.strip())
                try:
                    n = int(value.strip())
                except ValueError:
                    continue
                if name and n > 0:
                    platform_limits[name] = n

        # 显式平台限制
        explicit_limits = {
            "PATENTSEARCH_PLATFORM_LIMIT_GOOGLEPATENTS": "googlepatents",
        }
        for env_key, platform_key in explicit_limits.items():
            v = os.getenv(env_key)
            if v:
                try:
                    n = int(v.strip())
                    if n > 0:
                        platform_limits[platform_key] = n
                except ValueError:
                    pass

        per_platform = _env_int("PATENTSEARCH_PER_PLATFORM_LIMIT", 20)
        final_limit_max = _env_int("PATENTSEARCH_FINAL_LIMIT_MAX", 50)
        final_limit = _env_int("PATENTSEARCH_FINAL_LIMIT", 10)

        llm_max_concurrency = _env_int("PATENTSEARCH_LLM_MAX_CONCURRENCY", 1)
        summary_max_concurrency = _env_int("PATENTSEARCH_SUMMARY_MAX_CONCURRENCY", llm_max_concurrency)
        summary_batch_size = _env_int("PATENTSEARCH_SUMMARY_BATCH_SIZE", 1)
        summary_max_patents = _env_int("PATENTSEARCH_SUMMARY_MAX_PATENTS", final_limit)
        summary_abstract_max_chars = _env_int("PATENTSEARCH_SUMMARY_ABSTRACT_MAX_CHARS", 3000)
        rerank_timeout_s = float(os.getenv("PATENTSEARCH_RERANK_TIMEOUT_S", "30.0"))
        rerank_max_retries = _env_int("PATENTSEARCH_RERANK_MAX_RETRIES", 1)
        rerank_max_doc_chars = _env_int("PATENTSEARCH_RERANK_MAX_DOC_CHARS", 2000)

        return Settings(
            per_platform=per_platform,
            final_limit=final_limit,
            final_limit_max=final_limit_max,
            platform_limits=platform_limits,
            llm_base_url=(os.getenv("PATENTSEARCH_LLM_BASEURL") or "").strip(),
            llm_api_key=(os.getenv("PATENTSEARCH_LLM_APIKEY") or "").strip(),
            rerank_model=(os.getenv("PATENTSEARCH_RERANK_MODELNAME") or "").strip(),
            embed_model=(os.getenv("PATENTSEARCH_EMBED_MODELNAME") or "").strip(),
            summary_model=(os.getenv("PATENTSEARCH_SUMMARY_MODELNAME") or "").strip(),
            llm_max_concurrency=llm_max_concurrency,
            llm_max_retries=_env_int("PATENTSEARCH_LLM_MAX_RETRIES", 5),
            llm_retry_base_delay=float(os.getenv("PATENTSEARCH_LLM_RETRY_BASE_DELAY", "1.0")),
            llm_retry_max_delay=float(os.getenv("PATENTSEARCH_LLM_RETRY_MAX_DELAY", "30.0")),
            rerank_timeout_s=max(rerank_timeout_s, 0.1),
            rerank_max_retries=max(rerank_max_retries, 0),
            rerank_max_doc_chars=max(rerank_max_doc_chars, 200),
            summary_enabled=_env_bool("PATENTSEARCH_SUMMARY_ENABLED", True),
            summary_max_concurrency=summary_max_concurrency,
            summary_batch_size=summary_batch_size,
            summary_max_patents=summary_max_patents,
            summary_abstract_max_chars=summary_abstract_max_chars,
        )

    def limit_for_platform(self, platform: str) -> int:
        """获取指定平台的限制数量"""
        key = _norm_platform(platform)
        limit = self.platform_limits.get(key)
        if isinstance(limit, int) and limit > 0:
            return limit
        return max(int(self.per_platform), 1)
