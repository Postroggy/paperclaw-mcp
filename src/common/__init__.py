"""公共模块 - 被 paper_search 和 patent_search 共享"""
from __future__ import annotations

from .http_client import HTTPClient, HTTPStatusError
from .utils import normalize_whitespace

__all__ = ["HTTPClient", "HTTPStatusError", "normalize_whitespace"]
