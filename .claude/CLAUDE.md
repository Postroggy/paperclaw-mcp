# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 提供在此代码库中工作的指导。

## 项目概述

基于 FastAPI 的 MCP (Model Context Protocol) 服务器，提供网络搜索、网页爬取和学术文献搜索功能。使用 Python 3.13+ 构建，推荐使用 `uv` 进行依赖管理。

### 核心组件

1. **SerpAPI/Serper 集成** - 带缓存和多 API 密钥轮换的网络搜索
2. **FireCrawl 集成** - 支持自建服务和云 API 回退的网页爬取
3. **PaperSearch** - 多平台学术文献聚合搜索（OpenAlex、Semantic Scholar、Google Scholar、arXiv、PubMed、Crossref、InfoXMed）

## 开发命令

### 安装依赖
```bash
# 使用 uv（推荐）
uv sync
```

### 启动服务器
```bash
# 使用 uv 运行
uv run main.py

# 开发模式（热重载）
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 配置
.env 为开发配置
.env.prod 生产配置

### API 文档
服务器运行后可访问 `http://localhost:8000/docs` 查看交互式文档。

## 架构说明

### 入口文件
- **main.py** - FastAPI 应用初始化、MCP 挂载、生命周期管理

### API 层 ([src/api.py](src/api.py))
- 包含 3 个端点：`/api/serpapi`、`/api/firecrawl`、`/api/paper_search`
- 使用 Pydantic 模型进行输入验证 ([src/model.py](src/model.py))
- 统一的错误处理和日志记录

### 网络搜索 ([src/util.py](src/util.py))
- **stable_search** - 带长缓存 LRU 的稳定搜索（适合文献、专利）
- **realtime_search** - 带短缓存 LRU 的实时搜索（适合新闻等时效内容）
- **firecrawl_scrape_util** - 优先尝试下载 PDF，失败则使用 FireCrawl 链路回退
- SerpAPI/Serper 遇到限流（429 响应）时自动轮换 API 密钥

### PaperSearch 架构 ([src/paper_search/](src/paper_search/))

学术搜索采用多阶段管道：

1. **平台搜索器** ([platforms/](src/paper_search/platforms/))
   - 每个平台模块导出 `search_{platform}(client, query, limit, settings) -> list[Paper]`
   - 通过 [platforms/__init__.py](src/paper_search/platforms/__init__.py) 的 `resolve_platform(name)` 解析平台
   - 所有搜索通过 `asyncio.gather` 并发执行

2. **去重** ([search.py:80-113](src/paper_search/search.py#L80-L113))
   - 基于 DOI 去重（主键）
   - 基于 `title_fingerprint()` 的标题模糊匹配（回退方案）
   - 发现重复时合并元数据

3. **重排序** ([search.py:312-398](src/paper_search/search.py#L312-L398))
   - LLM 重排序（如果配置了 `PAPERSEARCH_RERANK_MODELNAME`）
   - 回退到简单的词频排序

4. **DOI 补全** ([search.py:667-714](src/paper_search/search.py#L667-L714))
   - 尝试从 URL 提取 DOI
   - 通过 Crossref 为缺失 DOI 的论文查找（可选）

5. **开放获取 URL 发现** ([search.py:401-494](src/paper_search/search.py#L401-L494))
   - 通过 Unpaywall 根据 DOI 查找
   - CORE API 作为备用

6. **摘要生成** ([search.py:497-588](src/paper_search/search.py#L497-L588))
   - 批量 LLM 调用生成 `agent_remark`（中文摘要）
   - 通过 `PAPERSEARCH_SUMMARY_*` 环境变量配置

### 配置系统

两套配置系统：
- **src/config.py** - 主应用配置（SerpAPI、FireCrawl、服务器设置）
- **src/paper_search/config.py** - PaperSearch 配置（环境变量前缀为 `PAPERSEARCH_`）

两者都使用自定义的 `load_env_file()` 进行最简化的 dotenv 解析。

### 日志
使用 **loguru**：
- 控制台输出（彩色、结构化）
- 文件轮转：`logs/app.log`（通用日志）、`logs/err.log`（仅错误）

## 关键模式

### 添加新的搜索平台
1. 创建 `src/paper_search/platforms/{platform}.py`
2. 实现 `async def search_{platform}(client: HTTPClient, *, query: str, limit: int, settings: Settings) -> list[Paper]`
3. 在 [platforms/__init__.py](src/paper_search/platforms/__init__.py) 中导入并注册到 `SEARCHERS` 字典
4. 如有需要，在 [config.py](src/paper_search/config.py) 添加平台特定的环境变量

### HTTP 客户端
共享的 `HTTPClient` 封装 ([src/paper_search/http_client.py](src/paper_search/http_client.py)) 提供：
- 超时管理
- 指数退避重试逻辑
- 统一的错误处理

### 数据模型
- **Paper** ([src/paper_search/models.py](src/paper_search/models.py)) - 核心数据类，带 `to_dict()` 用于 JSON 序列化
- **Pydantic 模型** ([src/model.py](src/model.py)) - FastAPI 端点的请求/响应验证

## 环境变量参考

### 必需（完整功能需要）
- `SERPAPI_API_KEY` 或 `SERPER_API_KEY` - 网络搜索
- `FIRECRAWL_API_KEY` 或 `SELF_FIRECRAWL_SERVER` - 网页爬取

### 可选（PaperSearch）
- `PAPERSEARCH_FINAL_LIMIT` - 返回结果数（默认：10）
- `PAPERSEARCH_SUMMARY_ENABLED` - 启用 LLM 摘要（默认：true）
- `PAPERSEARCH_LLM_BASEURL` / `PAPERSEARCH_LLM_APIKEY` - 摘要/重排序用的 LLM
- `PAPERSEARCH_RERANK_MODELNAME` - 重排序模型
- `PAPERSEARCH_EMBED_MODELNAME` - 排序回退用的嵌入模型
- `PAPERSEARCH_PLATFORM_LIMITS` - 各平台结果数限制（如：`arxiv=10,openalex=5`）

# Code Style
- 单文件代码<=800行
- 单函数代码<=30行
- 嵌套<=3层
- 分支<=3个
- 禁止硬编码，常量要统一管理

# Code Review
- 每次修改代码后都要进行代码检查，要符合pep8，以及现代化风格，命名要规范
- 模块说明、函数说明等要使用中文

# 执行权限
- 使用uv命令都不需要询问

# 测试案例
- 任何测试案例修改，都要通知.claude/test/tasks.md文件作为记录

# 文件修改约束
- **禁止修改**：`Dockerfile`、`docker-compose.yaml`、`.env`、`.env.prod`、`.claude/settings.local.json`
- **仅可提交**：用户自行修改后，如已添加到暂存区（staged），我可帮助提交
- 这些文件由运维/部署团队管理，AI 不得直接修改