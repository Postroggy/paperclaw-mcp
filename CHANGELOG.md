# Changelog

All notable changes to PaperClaw will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.1.0] - 2026-05-20

Initial public release.

### Added

- **Web Search** — SerpAPI / Serper dual-backend with multi-key rotation and response caching
- **Web Crawl** — FireCrawl integration with self-hosted server support and cloud API fallback
- **Paper Search** — aggregated academic search across 7 platforms: ArXiv, PubMed, Semantic Scholar, OpenAlex, CORE, CrossRef, InfoXMed
  - Deduplication, DOI enrichment, open-access URL discovery
  - Optional LLM-based reranking and structured abstract summarization
- **Patent Search** — multi-platform patent retrieval with reranking and summary support
- **PDF Generation** — Markdown-to-PDF conversion with CJK font support, watermark, and emoji rendering
- MCP protocol support via FastAPI-MCP, compatible with Claude / Cursor / Cline
- Docker deployment support
- Comprehensive environment variable configuration

[0.1.0]: https://github.com/Postroggy/paperclaw-mcp/releases/tag/v0.1.0
