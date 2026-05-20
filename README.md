<div align="center">

<img src="assets/logo.png" alt="AI4S Web Search MCP" width="280" />

# AI4S Web Search MCP

**面向 AI Agent 的多功能搜索服务**

专为科研场景设计的 MCP 服务器 · 学术文献 · 专利检索 · 网页爬取 · 一键接入 Claude / Cursor / Cline

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-MCP-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![MCP Protocol](https://img.shields.io/badge/MCP-Protocol-8A2BE2)](https://modelcontextprotocol.io)
[![uv](https://img.shields.io/badge/uv-package%20manager-DE5FE9?logo=uv)](https://docs.astral.sh/uv/)

</div>

---

## ✨ 功能特性

| 模块 | 功能 | 说明 |
|------|------|------|
| 🌐 **网络搜索** | SerpAPI / Serper | 双引擎支持，多 Key 自动轮换 + 请求缓存 |
| 🕷️ **网页爬取** | FireCrawl | 自建服务优先，云端 API 自动回退 |
| 📚 **学术搜索** | 7 平台聚合 | OpenAlex · Semantic Scholar · Google Scholar · arXiv · PubMed · Crossref · InfoXMed |
| 🔬 **专利搜索** | 多平台覆盖 | Google Patents · Lens.org 等 |
| 🤖 **AI 增强** | LLM 摘要 + 重排序 | 可选 OpenAI 兼容接口，生成结构化 `agent_remark` |
| 🔌 **MCP 协议** | 开箱即用 | 标准 MCP 端点，直接接入 Claude Desktop / Cursor / Cline |

---

## 🏗️ 架构概览

```
请求入口 (MCP / REST API)
        │
        ├── 🌐 网络搜索    →  SerpAPI / Serper + 缓存层
        ├── 🕷️ 网页爬取    →  FireCrawl (Self-hosted → Cloud fallback)
        │
        ├── 📚 学术搜索
        │       ├── 并发拉取 (7 平台)
        │       ├── 去重 + 字段合并
        │       ├── LLM 重排序 (可选)
        │       ├── DOI 补全 + OA URL 发现
        │       └── AI 摘要生成 (可选)
        │
        └── 🔬 专利搜索
                ├── 并发拉取 (多平台)
                ├── 去重 + 合并
                ├── LLM 重排序 (可选)
                └── AI 摘要生成 (可选)
```

---

## 🚀 快速开始

### 1. 安装依赖

推荐使用 [uv](https://docs.astral.sh/uv/)：

```bash
uv sync
```

<details>
<summary>或使用 pip</summary>

```bash
pip install -e .
```

</details>

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少填入以下密钥：

```env
# 网络搜索（二选一）
SERPAPI_API_KEY=your_serpapi_key
SERPER_API_KEY=your_serper_key

# 网页爬取
FIRECRAWL_API_KEY=your_firecrawl_key

# 学术搜索 AI 摘要（可选）
PAPERSEARCH_LLM_BASEURL=https://your-openai-compatible-host/v1
PAPERSEARCH_LLM_APIKEY=your_llm_key
```

> 完整配置项见 [环境变量参考](#-环境变量参考)

### 3. 启动服务

```bash
uv run main.py
```

服务将运行在 `http://localhost:8000`，交互式 API 文档见 `http://localhost:8000/docs`。

### 4. 接入 MCP 客户端

在 Claude Desktop / Cursor 等客户端中添加以下配置：

```json
{
  "mcpServers": {
    "ai4s-web-search": {
      "url": "http://localhost:8000/mcp"
    }
  }
}
```

---

## 🐳 Docker 部署

```bash
docker compose up -d
```

---

## 📡 API 端点

| 端点 | 方法 | 功能 |
|------|------|------|
| `/mcp` | — | MCP 协议入口 |
| `/api/serpapi` | POST | 网络搜索 |
| `/api/firecrawl` | POST | 网页爬取 |
| `/api/paper_search` | POST | 学术文献搜索 |
| `/api/patent_search` | POST | 专利搜索 |

### 示例：学术搜索

```bash
curl -X POST "http://localhost:8000/api/paper_search" \
  -H "Content-Type: application/json" \
  -d '{
    "q": "transformer attention mechanism",
    "platforms": ["arXiv", "OpenAlex", "SemanticScholar"],
    "final_limit": 10,
    "summary_enabled": false
  }'
```

### 示例：专利搜索

```bash
curl -X POST "http://localhost:8000/api/patent_search" \
  -H "Content-Type: application/json" \
  -d '{
    "q": "neural network accelerator",
    "limit": 10
  }'
```

---

## ⚙️ 环境变量参考

<details>
<summary>网络搜索 / 爬取</summary>

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `SERPAPI_API_KEY` | SerpAPI 密钥（逗号分隔多个） | — |
| `SERPER_API_KEY` | Serper 密钥 | — |
| `SEARCH_ENABLE` | 启用的搜索引擎 (`SERPAPI`/`SERPER`) | — |
| `FIRECRAWL_API_KEY` | FireCrawl 云端密钥 | — |
| `SELF_FIRECRAWL_SERVER` | 自建 FireCrawl 服务地址 | — |
| `FIRECRAWL_PRIORITY` | 加载优先级，如 `SELF,CLOUD` | `CLOUD` |

</details>

<details>
<summary>学术搜索 (PaperSearch)</summary>

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `PAPERSEARCH_PER_PLATFORM_LIMIT` | 每平台抓取数量 | `10` |
| `PAPERSEARCH_FINAL_LIMIT` | 最终返回数量 | `10` |
| `PAPERSEARCH_FINAL_LIMIT_MAX` | 用户可设置的上限 | `50` |
| `PAPERSEARCH_SUMMARY_ENABLED` | 启用 AI 摘要 | `true` |
| `PAPERSEARCH_LLM_BASEURL` | LLM 接口地址 (OpenAI 兼容) | — |
| `PAPERSEARCH_LLM_APIKEY` | LLM API Key | — |
| `PAPERSEARCH_SUMMARY_MODELNAME` | 摘要模型名 | — |
| `PAPERSEARCH_SEMANTICSCHOLAR_API_KEY` | Semantic Scholar Key（可选） | — |
| `PAPERSEARCH_CORE_API_KEY` | CORE OA Key（可选） | — |
| `PAPERSEARCH_CONTACT_EMAILS` | 礼貌邮箱，提升部分平台限速 | — |

</details>

<details>
<summary>专利搜索 (PatentSearch)</summary>

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `PATENTSEARCH_ENABLED` | 启用专利搜索 | `true` |
| `PATENTSEARCH_PER_PLATFORM_LIMIT` | 每平台抓取数量 | `50` |
| `PATENTSEARCH_FINAL_LIMIT` | 最终返回数量 | `10` |
| `PATENTSEARCH_SUMMARY_ENABLED` | 启用 AI 摘要 | `true` |
| `PATENTSEARCH_LLM_BASEURL` | LLM 接口地址 | — |
| `PATENTSEARCH_LLM_APIKEY` | LLM API Key | — |
| `LENS_API_KEY` | Lens.org API Key（可选） | — |

</details>

---

## 📁 项目结构

```
.
├── main.py                      # 应用入口
├── src/
│   ├── api.py                   # REST API 端点
│   ├── model.py                 # 请求/响应数据模型
│   ├── config.py                # 全局配置
│   ├── util.py                  # 工具函数
│   ├── paper_search/            # 学术搜索模块
│   │   ├── search.py            # 核心搜索逻辑
│   │   ├── platforms/           # 各平台搜索适配器
│   │   ├── models.py            # Paper 数据模型
│   │   └── llm.py               # LLM 调用封装
│   └── patent_search/           # 专利搜索模块
│       ├── search.py
│       ├── platforms/
│       └── models.py
├── tests/                       # 测试用例
├── .env.example                 # 环境变量模板
├── docker-compose.yaml
├── Dockerfile
└── pyproject.toml
```

---

## 🤝 贡献

欢迎 Issue 和 Pull Request！详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/your-feature`)
3. 提交变更 (`git commit -m 'feat: add some feature'`)
4. 推送分支 (`git push origin feature/your-feature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目基于 [AGPL-3.0](LICENSE) 协议开源。

- ✅ 允许：个人使用、学习、开源项目集成（需保持开源）
- ❌ 商业使用需单独获得授权，请联系 [Postroggy@gmail.com](mailto:Postroggy@gmail.com)

---

<div align="center">

Made with ❤️ by [Postroggy](https://github.com/Postroggy) @ SCNU

</div>
