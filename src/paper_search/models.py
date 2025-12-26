from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Paper:
    title: str
    abstract: str
    url: str
    doi: str
    authors: str
    source_platform: str

    pdf_url: str = ""
    oa_paper_url: str = ""
    agent_remark: str = ""

    # Internal fields (not part of the public output schema)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, str]:
        return {
            "title": self.title,
            "pdf_url": self.pdf_url,
            "oa_paper_url": self.oa_paper_url,
            "agent_remark": self.agent_remark,
            "abstract": self.abstract,
            "url": self.url,
            "doi": self.doi,
            "authors": self.authors,
            "source_platform": self.source_platform,
        }
