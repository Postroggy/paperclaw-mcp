"""公共模块 - 被 paper_search 和 patent_search 共享"""

from __future__ import annotations

from .config_loader import load_env_file, env_bool, env_int, env_float, maybe_env_int
from .deduplication import merge_unique, dedupe_by_unique_key
from .http_client import HTTPClient, HTTPStatusError
from .utils import normalize_whitespace, norm_platform

__all__ = [
    # Config
    "load_env_file",
    "env_bool",
    "env_int",
    "env_float",
    "maybe_env_int",
    # Deduplication
    "merge_unique",
    "dedupe_by_unique_key",
    # HTTP
    "HTTPClient",
    "HTTPStatusError",
    # Utils
    "normalize_whitespace",
    "norm_platform",
]
