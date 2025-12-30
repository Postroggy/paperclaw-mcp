# Web Search MCP Server

基于 FastAPI-MCP 构建的 MCP 服务器，提供 SerpAPI 搜索、FireCrawl 爬虫，以及学术搜索（paper_search）工具。

## 功能特性

- **SerpAPI 搜索工具**: 使用 SerpAPI 执行网络搜索
- **FireCrawl 爬虫工具**: 爬取网页内容和映射网站链接
- **PaperSearch 学术搜索工具**: 聚合 OpenAlex / Semantic Scholar / Google Scholar / arXiv / PubMed / Crossref / InfoXMed，并可选生成中文摘要（`agent_remark`）
- **MCP 协议支持**: 通过 MCP 协议提供工具给 AI 应用使用
- **日志管理**: 使用 loguru 进行日志记录和管理

## 安装依赖

```bash
pip install -e .
```

或者使用 uv:

```bash
uv sync
```

## 配置

1. 准备 `.env`（可从 `.env.prod` 复制）：
   ```bash
   cp .env.prod .env
   ```

2. 编辑 `.env` 文件，填入您的 API 密钥（不要提交真实密钥）：
   ```env
   # SerpAPI配置
   SERPAPI_API_KEY=your_serpapi_key_here
   
   # FireCrawl配置
   FIRECRAWL_API_KEY=your_firecrawl_key_here

   # PaperSearch（可选）
   # 平台与返回数量
   PAPERSEARCH_PER_PLATFORM_LIMIT=10
   PAPERSEARCH_FINAL_LIMIT=10
   PAPERSEARCH_FINAL_LIMIT_MAX=50
   # 是否生成 agent_remark（开启会明显变慢，且依赖 LLM 配置）
   PAPERSEARCH_SUMMARY_ENABLED=0

   # 平台 API Keys / 访问身份（部分平台建议提供邮箱/工具名）
   PAPERSEARCH_SEMANTICSCHOLAR_API_KEY=your_semantic_scholar_key_here
   PAPERSEARCH_CORE_API_KEY=your_core_key_here
   PAPERSEARCH_NCBI_API_KEY=your_ncbi_key_here
   PAPERSEARCH_CONTACT_EMAILS=you@example.com,alt@example.com
   PAPERSEARCH_UNPAYWALL_EMAIL=you@example.com

   # AI 摘要（OpenAI-compatible）
   PAPERSEARCH_LLM_BASEURL=https://your-openai-compatible-host/v1
   PAPERSEARCH_LLM_APIKEY=your_llm_key_here
   PAPERSEARCH_SUMMARY_MODELNAME=gpt-4o

   # InfoXMed（可选：0=all, 1=PubMed, 2=guidelines, 3=zh_journal）
   PAPERSEARCH_INFOXMED_CATEGORY=0
   
   # 服务器配置
   HOST=0.0.0.0
   PORT=8000
   DEBUG=True
   
   # 日志配置
   LOG_LEVEL=INFO
   ```

需要获取以下 API 密钥：

1. [SerpAPI Key](https://serpapi.com/)
2. [FireCrawl Key](https://www.firecrawl.dev/)

## 日志管理

本项目使用 [loguru](https://github.com/Delgan/loguru) 进行日志管理，具有以下特性：

- 控制台实时日志输出
- 文件日志记录（按大小轮转）
- 错误日志分离
- 日志压缩和保留策略

日志文件位置：
- 通用日志: `logs/app.log`
- 错误日志: `logs/err.log`

## 运行服务器

```bash
python main.py
```

或者使用 uv:

```bash
uv run main.py
```

服务器将在 `http://localhost:8000` 上运行。

## 具体使用文档地址`http://localhost:8000/docs`

## API 端点

- **MCP 端点**: `http://localhost:8000/mcp`
- **SerpAPI 搜索**: `POST /api/serpapi`
- **FireCrawl 爬虫**: `POST /api/firecrawl`
- **PaperSearch 学术搜索**: `POST /api/paper_search`

## 使用方法

### 1. 作为 MCP 工具使用

通过 `http://localhost:8000/mcp` 端点连接到 MCP 服务器，可以使用以下工具：

1. **serpapi_search**: 执行网络搜索
2. **firecrawl_crawl**: 爬取网页内容
3. **paper_search**: 学术搜索（多平台聚合）

### 2. 直接调用 API

#### SerpAPI 搜索

```bash
curl -X POST "http://localhost:8000/api/serpapi" \
     -H "Content-Type: application/json" \
     -d '{"q": "人工智能最新进展", "engine": "google"}'
```

#### FireCrawl 爬虫

```bash
curl -X POST "http://localhost:8000/api/firecrawl" \
     -H "Content-Type: application/json" \
     -d '{"url": "https://example.com"}'
```

#### PaperSearch 学术搜索
	
```bash
curl -X POST "http://localhost:8000/api/paper_search" \
     -H "Content-Type: application/json" \
     -d '{
       "q": "transformer attention",
       "platforms": ["GoogleScholar", "arXiv", "OpenAlex", "SemanticScholar", "PubMed", "Crossref", "InfoXMed"],
       "final_limit": 10,
       "summary_enabled": false
     }'
```

说明：
- `platforms` 为空时使用默认平台；支持：`OpenAlex`、`SemanticScholar`、`GoogleScholar`、`arXiv`、`PubMed`、`Crossref`、`InfoXMed`。
- `final_limit` 为空时读取 `.env` 的 `PAPERSEARCH_FINAL_LIMIT`，且会被 `PAPERSEARCH_FINAL_LIMIT_MAX` 限制；若检索不足会返回已找到的结果。
- `summary_enabled` 为空时读取 `.env` 的 `PAPERSEARCH_SUMMARY_ENABLED`；开启后会调用 LLM 生成 `agent_remark`（未配置/生成失败时 `agent_remark` 为空字符串）。
- `GoogleScholar` 的 `abstract` 来自搜索结果 snippet（可能带省略号）；如需更完整摘要，建议同时启用 `arXiv/OpenAlex/SemanticScholar` 等元数据平台进行合并补全。

##### 配置参数

```
# PaperSearch - 可配置项总览

# --- 结果条数 ---
# PAPERSEARCH_PER_PLATFORM_LIMIT=10            # 每个平台初始抓取条数（默认值）
# PAPERSEARCH_FINAL_LIMIT=10                   # 最终返回条数（聚合/去重/排序后截断）

# 各平台单独抓取条数（覆盖 PAPERSEARCH_PER_PLATFORM_LIMIT）
# PAPERSEARCH_PLATFORM_LIMIT_OPENALEX=10
# PAPERSEARCH_PLATFORM_LIMIT_SEMANTICSCHOLAR=10
# PAPERSEARCH_PLATFORM_LIMIT_ARXIV=10
# PAPERSEARCH_PLATFORM_LIMIT_PUBMED=10
# PAPERSEARCH_PLATFORM_LIMIT_CROSSREF=10

# 可选：一行映射（可与上面单独配置混用；单独配置优先）
# PAPERSEARCH_PLATFORM_LIMITS=arxiv=10,openalex=5,pubmed=10

# --- 平台身份 / Key（可选但建议） ---
# PAPERSEARCH_CONTACT_EMAIL=you@example.com    # 单邮箱（用于礼貌标识/限流）
# PAPERSEARCH_CONTACT_EMAILS=a@x.com,b@y.com   # 多邮箱（逗号分隔；取第一个非空）
# PAPERSEARCH_OPENALEX_MAILTO=you@example.com
# PAPERSEARCH_CROSSREF_MAILTO=you@example.com
# PAPERSEARCH_UNPAYWALL_EMAIL=you@example.com
# PAPERSEARCH_TOOL_NAME=papersearch
# PAPERSEARCH_NCBI_API_KEY=                    # PubMed eutils API Key（可选）

# 请求保护（可选，防止滥用/DoS）
# PAPERSEARCH_QUERY_MAX_CHARS=512              # q 最大长度（字符数；0 表示不限制）
# PAPERSEARCH_PLATFORMS_MAX=10                 # platforms 最大数量（0 表示不限制）

# PAPERSEARCH_SEMANTICSCHOLAR_API_KEY=         # Semantic Scholar（可选）
# PAPERSEARCH_CORE_API_KEY=                    # CORE（用于 OA fulltext 发现；可选）

# 是否开启 AI 总结生成 agent_remark，默认为true
# PAPERSEARCH_SUMMARY_ENABLED=true

# --- LLM（OpenAI 兼容） ---
# PAPERSEARCH_LLM_BASEURL=https://host/v1
# PAPERSEARCH_LLM_APIKEY=sk-...
# PAPERSEARCH_RANK_MODELNAME=                  # 目前未启用 LLM 排序可不填
# PAPERSEARCH_SUMMARY_MODELNAME=

# LLM 重试/并发（可选）
# PAPERSEARCH_LLM_MAX_CONCURRENCY=1
# PAPERSEARCH_LLM_MAX_RETRIES=5
# PAPERSEARCH_LLM_RETRY_BASE_DELAY=1.0
# PAPERSEARCH_LLM_RETRY_MAX_DELAY=30.0

# --- 摘要生成性能/行为（可选） ---
# PAPERSEARCH_SUMMARY_ENABLED=true
# PAPERSEARCH_SUMMARY_MAX_CONCURRENCY=1        # 不设则可与 LLM 并发一致
# PAPERSEARCH_SUMMARY_BATCH_SIZE=1             # >1 时启用批量摘要（减少请求次数）
# PAPERSEARCH_SUMMARY_MAX_PAPERS=10            # 最多生成摘要的论文数
# PAPERSEARCH_SUMMARY_ABSTRACT_MAX_CHARS=3000  # 每篇摘要输入截断

# 重排序模型配置
# PAPERSEARCH_RERANK_TIMEOUT_S（默认 30s）
# PAPERSEARCH_RERANK_MAX_RETRIES（默认 1）
# PAPERSEARCH_RERANK_MAX_DOC_CHARS（默认 2000截断，越小越快）  

# --- 调试/存储（可选） ---
# PAPERSEARCH_DEBUG=false
# PAPERSEARCH_STORAGE_DIR=storage
# PAPERSEARCH_INTERNAL_PDF_URL_TEMPLATE=/rootAgent/api/download_paper?doi={doi}
# PAPERSEARCH_INTERNAL_PDF_URL_NO_DOI_TEMPLATE=/rootAgent/api/download_paper?title_hash={title_hash}
```

## 项目结构

```
.
├── main.py                 # 主应用入口
├── src/                    # FastAPI + MCP 服务代码
│   └── paper_search/       # 学术搜索实现（多平台聚合）
├── logs/                   # 运行时日志目录（自动创建）
├── .env                    # 配置文件
├── README.md
└── pyproject.toml          # 项目配置
```
