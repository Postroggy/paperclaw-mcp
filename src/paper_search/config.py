from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final


_LOADED_ENV_FILES: set[Path] = set()


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def load_env_file(env_path: str | os.PathLike[str] = ".env", *, override: bool = False) -> None:
    """
    Minimal .env loader (dotenv-compatible enough for this project).
    - Supports KEY=VALUE and KEY = "VALUE" (spaces around '=').
    - Ignores blank lines and comments starting with '#'.
    """
    path = Path(env_path)
    if not path.exists():
        return
    if not override and path in _LOADED_ENV_FILES:
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = _strip_quotes(value.strip())
        if not key:
            continue
        if not override and key in os.environ:
            continue
        os.environ[key] = value
    _LOADED_ENV_FILES.add(path)


DEFAULT_USER_AGENT: Final[str] = "PaperSearch/0.1"


def _env_bool(key: str, default: bool) -> bool:
    raw = os.getenv(key)
    if raw is None:
        return default
    val = raw.strip().lower()
    if val in {"1", "true", "yes", "y", "on"}:
        return True
    if val in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _env_int(key: str, default: int) -> int:
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def _env_float(key: str, default: float) -> float:
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return float(str(raw).strip())
    except ValueError:
        return default


def _maybe_env_int(key: str) -> int | None:
    raw = os.getenv(key)
    if raw is None:
        return None
    try:
        return int(str(raw).strip())
    except ValueError:
        return None


def _norm_platform(name: str) -> str:
    return "".join(ch for ch in (name or "").casefold() if ch.isalnum())


@dataclass(frozen=True)
class Settings:
    per_platform: int = 10
    final_limit: int = 10
    final_limit_max: int = 50
    platform_limits: dict[str, int] = field(default_factory=dict)
    query_max_chars: int = 512
    platforms_max: int = 10

    # Contact identity (polite pool / rate-limit)
    contact_email: str = ""
    tool_name: str = "papersearch"

    # PubMed
    ncbi_api_key: str = ""

    # Semantic Scholar
    semantic_api_key: str = ""

    # CORE (Connecting Repositories)
    core_api_key: str = ""

    # Unpaywall
    unpaywall_email: str = ""

    # OpenAlex/Crossref
    openalex_mailto: str = ""
    crossref_mailto: str = ""

    # InfoXMed
    infoxmed_category: int = 0  # 0=all, 1=PubMed, 2=guidelines, 3=zh_journal
    infoxmed_field: str = ""
    infoxmed_filter: str = ""
    infoxmed_sort: str = ""

    # LLM (OpenAI-compatible)
    llm_base_url: str = ""
    llm_api_key: str = ""
    rank_model: str = ""
    embed_model: str = ""
    rerank_model: str = ""
    summary_model: str = ""

    # LLM runtime controls
    llm_max_concurrency: int = 1
    llm_max_retries: int = 5
    llm_retry_base_delay: float = 1.0
    llm_retry_max_delay: float = 30.0

    # Rerank controls
    rerank_timeout_s: float = 30.0
    rerank_max_retries: int = 1
    rerank_max_doc_chars: int = 2000

    # Summary behavior controls (performance knobs)
    summary_enabled: bool = True
    summary_max_concurrency: int = 1
    summary_batch_size: int = 1
    summary_max_papers: int = 10
    summary_abstract_max_chars: int = 3000

    # OA URL discovery knobs
    oa_max_concurrency: int = 5

    # DOI enrichment knobs (Crossref)
    doi_enrich_enabled: bool = True
    doi_enrich_timeout_s: float = 5.0
    doi_enrich_max_concurrency: int = 2

    # Storage
    storage_dir: Path = Path("storage")
    pdf_dirname: str = "pdfs"

    # Internal "pdf_url" string template
    internal_pdf_url_template: str = "/rootAgent/api/download_paper?doi={doi}"
    internal_pdf_url_no_doi_template: str = "/rootAgent/api/download_paper?title_hash={title_hash}"

    @property
    def pdf_dir(self) -> Path:
        return self.storage_dir / self.pdf_dirname

    def limit_for_platform(self, platform: str) -> int:
        key = _norm_platform(platform)
        limit = self.platform_limits.get(key)
        if isinstance(limit, int) and limit > 0:
            return limit
        return max(int(self.per_platform), 1)

    @staticmethod
    def from_env() -> "Settings":
        contact_email = (os.getenv("PAPERSEARCH_CONTACT_EMAIL") or "").strip()
        if not contact_email:
            raw = os.getenv("PAPERSEARCH_CONTACT_EMAILS") or ""
            contact_email = next((e.strip() for e in raw.split(",") if e.strip()), "")

        openalex_mailto = (os.getenv("PAPERSEARCH_OPENALEX_MAILTO") or "").strip() or contact_email
        crossref_mailto = (os.getenv("PAPERSEARCH_CROSSREF_MAILTO") or "").strip() or contact_email
        unpaywall_email = (os.getenv("PAPERSEARCH_UNPAYWALL_EMAIL") or "").strip() or contact_email

        storage_dir = Path(os.getenv("PAPERSEARCH_STORAGE_DIR", "storage")).expanduser()

        per_platform = _env_int("PAPERSEARCH_PER_PLATFORM_LIMIT", 10)
        final_limit_max = _env_int("PAPERSEARCH_FINAL_LIMIT_MAX", 50)
        if final_limit_max <= 0:
            final_limit_max = 50

        final_limit = _env_int("PAPERSEARCH_FINAL_LIMIT", 10)
        if final_limit <= 0:
            final_limit = 10
        final_limit = min(final_limit, final_limit_max)

        query_max_chars = _env_int("PAPERSEARCH_QUERY_MAX_CHARS", 512)
        platforms_max = _env_int("PAPERSEARCH_PLATFORMS_MAX", 10)

        llm_max_concurrency = _env_int("PAPERSEARCH_LLM_MAX_CONCURRENCY", 1)
        summary_max_concurrency = _env_int("PAPERSEARCH_SUMMARY_MAX_CONCURRENCY", llm_max_concurrency)
        summary_batch_size = _env_int("PAPERSEARCH_SUMMARY_BATCH_SIZE", 1)
        summary_max_papers = _env_int("PAPERSEARCH_SUMMARY_MAX_PAPERS", final_limit)
        summary_abstract_max_chars = _env_int("PAPERSEARCH_SUMMARY_ABSTRACT_MAX_CHARS", 3000)
        oa_max_concurrency = _env_int("PAPERSEARCH_OA_MAX_CONCURRENCY", 5)
        doi_enrich_enabled = _env_bool("PAPERSEARCH_DOI_ENRICH_ENABLED", True)
        doi_enrich_timeout_s = _env_float("PAPERSEARCH_DOI_ENRICH_TIMEOUT_S", 5.0)
        doi_enrich_max_concurrency = _env_int("PAPERSEARCH_DOI_ENRICH_MAX_CONCURRENCY", 2)
        rerank_timeout_s = _env_float("PAPERSEARCH_RERANK_TIMEOUT_S", 30.0)
        rerank_max_retries = _env_int("PAPERSEARCH_RERANK_MAX_RETRIES", 1)
        rerank_max_doc_chars = _env_int("PAPERSEARCH_RERANK_MAX_DOC_CHARS", 2000)

        platform_limits: dict[str, int] = {}

        # Optional: compact mapping like "arxiv=10,openalex=5"
        raw_limits = (os.getenv("PAPERSEARCH_PLATFORM_LIMITS") or "").strip()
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

        # Explicit per-platform overrides (higher priority)
        explicit_limits = {
            "PAPERSEARCH_PLATFORM_LIMIT_OPENALEX": "openalex",
            "PAPERSEARCH_PLATFORM_LIMIT_SEMANTICSCHOLAR": "semanticscholar",
            "PAPERSEARCH_PLATFORM_LIMIT_ARXIV": "arxiv",
            "PAPERSEARCH_PLATFORM_LIMIT_PUBMED": "pubmed",
            "PAPERSEARCH_PLATFORM_LIMIT_CROSSREF": "crossref",
            "PAPERSEARCH_PLATFORM_LIMIT_INFOXMED": "infoxmed",
            "PAPERSEARCH_PLATFORM_LIMIT_GOOGLESCHOLAR": "googlescholar",
        }
        for env_key, platform_key in explicit_limits.items():
            v = _maybe_env_int(env_key)
            if v is not None and v > 0:
                platform_limits[platform_key] = v

        return Settings(
            per_platform=per_platform,
            final_limit=final_limit,
            final_limit_max=final_limit_max,
            platform_limits=platform_limits,
            query_max_chars=max(int(query_max_chars), 0),
            platforms_max=max(int(platforms_max), 0),
            contact_email=contact_email,
            tool_name=(os.getenv("PAPERSEARCH_TOOL_NAME") or "papersearch").strip() or "papersearch",
            ncbi_api_key=(os.getenv("PAPERSEARCH_NCBI_API_KEY") or "").strip(),
            semantic_api_key=(os.getenv("PAPERSEARCH_SEMANTICSCHOLAR_API_KEY") or "").strip(),
            core_api_key=(os.getenv("PAPERSEARCH_CORE_API_KEY") or "").strip(),
            unpaywall_email=unpaywall_email,
            openalex_mailto=openalex_mailto,
            crossref_mailto=crossref_mailto,
            infoxmed_category=_env_int("PAPERSEARCH_INFOXMED_CATEGORY", 0),
            infoxmed_field=(os.getenv("PAPERSEARCH_INFOXMED_FIELD") or "").strip(),
            infoxmed_filter=(os.getenv("PAPERSEARCH_INFOXMED_FILTER") or "").strip(),
            infoxmed_sort=(os.getenv("PAPERSEARCH_INFOXMED_SORT") or "").strip(),
            llm_base_url=(os.getenv("PAPERSEARCH_LLM_BASEURL") or "").strip(),
            llm_api_key=(os.getenv("PAPERSEARCH_LLM_APIKEY") or "").strip(),
            rank_model=(os.getenv("PAPERSEARCH_RANK_MODELNAME") or "").strip(),
            embed_model=(os.getenv("PAPERSEARCH_EMBED_MODELNAME") or "").strip(),
            rerank_model=(os.getenv("PAPERSEARCH_RERANK_MODELNAME") or "").strip(),
            summary_model=(os.getenv("PAPERSEARCH_SUMMARY_MODELNAME") or "").strip(),
            llm_max_concurrency=llm_max_concurrency,
            llm_max_retries=_env_int("PAPERSEARCH_LLM_MAX_RETRIES", 5),
            llm_retry_base_delay=_env_float("PAPERSEARCH_LLM_RETRY_BASE_DELAY", 1.0),
            llm_retry_max_delay=_env_float("PAPERSEARCH_LLM_RETRY_MAX_DELAY", 30.0),
            rerank_timeout_s=max(float(rerank_timeout_s), 0.1),
            rerank_max_retries=max(int(rerank_max_retries), 0),
            rerank_max_doc_chars=max(int(rerank_max_doc_chars), 200),
            summary_enabled=_env_bool("PAPERSEARCH_SUMMARY_ENABLED", True),
            summary_max_concurrency=summary_max_concurrency,
            summary_batch_size=summary_batch_size,
            summary_max_papers=summary_max_papers,
            summary_abstract_max_chars=summary_abstract_max_chars,
            oa_max_concurrency=max(int(oa_max_concurrency), 1),
            doi_enrich_enabled=bool(doi_enrich_enabled),
            doi_enrich_timeout_s=max(float(doi_enrich_timeout_s), 0.1),
            doi_enrich_max_concurrency=max(int(doi_enrich_max_concurrency), 1),
            storage_dir=storage_dir,
            internal_pdf_url_template=(os.getenv("PAPERSEARCH_INTERNAL_PDF_URL_TEMPLATE") or "").strip()
            or "/rootAgent/api/download_paper?doi={doi}",
            internal_pdf_url_no_doi_template=(os.getenv("PAPERSEARCH_INTERNAL_PDF_URL_NO_DOI_TEMPLATE") or "").strip()
            or "/rootAgent/api/download_paper?title_hash={title_hash}",
        )
