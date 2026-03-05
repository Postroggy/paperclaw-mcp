"""LLM 调用模块（复用 paper_search）"""

from __future__ import annotations

# 直接导入 paper_search 的 LLM 功能
from src.paper_search.llm import (
    LLMConfig,
    embeddings,
    rerank,
    generate_agent_remark,
    generate_agent_remarks_batch,
)

__all__ = [
    "LLMConfig",
    "embeddings",
    "rerank",
    "generate_agent_remark",
    "generate_agent_remarks_batch",
]
