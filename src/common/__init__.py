"""公共模块 - 被 paper_search 和 patent_search 共享"""

from __future__ import annotations

from .config_loader import env_bool, env_float, env_int, load_env_file, maybe_env_int
from .deduplication import dedupe_by_unique_key, merge_unique
from .http_client import HTTPClient, HTTPStatusError
from .utils import norm_platform, normalize_whitespace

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
