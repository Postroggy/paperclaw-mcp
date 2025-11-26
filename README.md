# Web Search MCP Server

基于 FastAPI-MCP 构建的 MCP 服务器，提供 SerpAPI 搜索和 FireCrawl 爬虫工具。

## 功能特性

- **SerpAPI 搜索工具**: 使用 SerpAPI 执行网络搜索
- **FireCrawl 爬虫工具**: 爬取网页内容和映射网站链接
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

1. 复制 `.env` 文件并重命名为 `.env`：
   ```bash
   cp .env.example .env
   ```

2. 编辑 `.env` 文件，填入您的 API 密钥：
   ```env
   # SerpAPI配置
   SERPAPI_API_KEY=your_serpapi_key_here
   
   # FireCrawl配置
   FIRECRAWL_API_KEY=your_firecrawl_key_here
   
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
- 通用日志: `logs/web_search_mcp.log`
- 错误日志: `logs/errors.log`

## 运行服务器

```bash
python app/main.py
```

或者使用 uv:

```bash
uv run app/main.py
```

服务器将在 `http://localhost:8000` 上运行。

## 具体使用文档地址`http://localhost:8000/docs`

## API 端点

- **MCP 端点**: `http://localhost:8000/mcp`
- **SerpAPI 搜索**: `POST /api/serpapi`
- **FireCrawl 爬虫**: `POST /api/firecrawl`

## 使用方法

### 1. 作为 MCP 工具使用

通过 `http://localhost:8000/mcp` 端点连接到 MCP 服务器，可以使用以下工具：

1. **serpapi_search**: 执行网络搜索
2. **firecrawl_crawl**: 爬取网页内容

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


## 项目结构

```
web_search_mcp/
├── app/
│   ├── src/
│   │   ├── api.py          # 工具实现
│   │   ├── config.py       # 配置管理
│   │   ├── logger.py       # 日志管理
│   │   └── model.py        # 数据模型
│   └── main.py             # 主应用入口
├── logs/                   # 日志文件目录
├── .env                    # 配置文件
├── README.md
└── pyproject.toml          # 项目配置
```