from __future__ import annotations

import re
from typing import Any

from src.util import stable_search

from ..config import Settings
from ..http_client import HTTPClient
from ..models import Paper
from ..utils import normalize_doi, normalize_whitespace

_DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE)


def _extract_doi(*texts: str) -> str:
    for text in texts:
        if not text:
            continue
        # Handle direct doi.org URLs too.
        doi = normalize_doi(text)
        if doi.startswith("10."):
            return doi

        match = _DOI_RE.search(text)
        if match:
            return normalize_doi(match.group(0).rstrip(").,;"))
    return ""


def _authors_from_publication_info(publication_info: Any) -> str:
    if not isinstance(publication_info, dict):
        return ""

    names: list[str] = []
    authors = publication_info.get("authors") or []
    if isinstance(authors, list):
        for author in authors:
            if isinstance(author, dict):
                name = normalize_whitespace(author.get("name") or "")
            else:
                name = normalize_whitespace(str(author))
            if name:
                names.append(name)
    if names:
        return "; ".join(names)

    summary = normalize_whitespace(publication_info.get("summary") or "")
    if not summary:
        return ""
    first = summary.split(" - ", 1)[0].replace("…", "").strip()
    parts = [
        normalize_whitespace(p) for p in first.split(",") if normalize_whitespace(p)
    ]
    return "; ".join(parts)


def _oa_pdf_url(item: dict[str, Any]) -> str:
    resources = item.get("resources") or []
    if isinstance(resources, list):
        for resource in resources:
            if not isinstance(resource, dict):
                continue
            link = normalize_whitespace(resource.get("link") or "")
            if not link:
                continue
            file_format = normalize_whitespace(
                resource.get("file_format") or ""
            ).casefold()
            if file_format == "pdf" or link.casefold().endswith(".pdf"):
                return link

        for resource in resources:
            if not isinstance(resource, dict):
                continue
            link = normalize_whitespace(resource.get("link") or "")
            if link:
                return link

    for key in ("pdf_url", "pdfUrl"):
        link = normalize_whitespace(item.get(key) or "")
        if link:
            return link

    return ""


async def search_google_scholar(
    client: HTTPClient, *, query: str, limit: int, settings: Settings
) -> list[Paper]:
    """
    Google Scholar via the project's unified search provider (Serper / SerpAPI).
    This uses `src.util.search_server(..., engine="google_scholar")` under the hood.
    """
    _ = (client, settings)  # signature parity; underlying client is in src.util

    try:
        results = await stable_search(query=query, engine="google_scholar")
    except Exception:
        return []
    if not isinstance(results, list):
        return []

    papers: list[Paper] = []
    for item in results[:limit]:
        if not isinstance(item, dict):
            continue
        title = normalize_whitespace(item.get("title") or "")
        if not title:
            continue
        snippet = normalize_whitespace(item.get("snippet") or "")

        url = normalize_whitespace(item.get("link") or "")
        doi = _extract_doi(url, snippet)
        if not url and doi:
            url = f"https://doi.org/{doi}"

        authors = _authors_from_publication_info(item.get("publication_info"))

        p = Paper(
            title=title,
            abstract=snippet,
            url=url,
            doi=doi,
            authors=authors,
            source_platform="GoogleScholar",
        )
        p.oa_paper_url = _oa_pdf_url(item)
        cited_by = ((item.get("inline_links") or {}).get("cited_by") or {}).get("total")
        if cited_by is not None:
            p.extra["cited_by"] = cited_by

        papers.append(p)
    return papers
