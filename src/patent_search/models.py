"""专利数据模型"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Patent:
    """专利数据模型

    包含基础字段、日期信息、分类号和高级分析字段。
    """
    # 基础字段
    title: str                      # 专利标题
    abstract: str                   # 摘要
    patent_number: str              # 专利号（公开号）
    application_number: str = ""    # 申请号
    assignee: str = ""              # 申请人/专利权人
    inventors: str = ""             # 发明人（分号分隔）

    # 日期信息
    filing_date: str = ""           # 申请日
    publication_date: str = ""      # 公开日
    priority_date: str = ""         # 优先权日

    # 分类号
    ipc_codes: str = ""             # IPC分类号（分号分隔）
    cpc_codes: str = ""             # CPC分类号
    uspc_codes: str = ""            # USPC分类号

    # 高级分析
    claims: str = ""                # 权利要求书
    claims_text: str = ""           # 权利要求纯文本（用于分析）
    citations: list[str] = field(default_factory=list)   # 引用专利号
    cited_by: list[str] = field(default_factory=list)    # 被引用专利号
    family_members: list[str] = field(default_factory=list)  # 同族专利号

    # 元数据
    source_platform: str = ""       # 来源平台
    url: str = ""                   # 专利详情页URL
    pdf_url: str = ""                # PDF 下载链接
    status: str = ""                # 法律状态
    agent_remark: str = ""          # LLM生成的分析摘要

    # 内部字段
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典，用于 JSON 序列化"""
        return {
            "title": self.title,
            "abstract": self.abstract,
            "patent_number": self.patent_number,
            "application_number": self.application_number,
            "assignee": self.assignee,
            "inventors": self.inventors,
            "filing_date": self.filing_date,
            "publication_date": self.publication_date,
            "priority_date": self.priority_date,
            "ipc_codes": self.ipc_codes,
            "cpc_codes": self.cpc_codes,
            "uspc_codes": self.uspc_codes,
            "claims": self.claims,
            "citations": self.citations,
            "cited_by": self.cited_by,
            "family_members": self.family_members,
            "source_platform": self.source_platform,
            "url": self.url,
            "pdf_url": self.pdf_url,
            "status": self.status,
            "agent_remark": self.agent_remark,
        }
