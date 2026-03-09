# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 提供在此代码库中工作的指导。

---

## 目录

1. [项目概述](#项目概述)
2. [开发命令](#开发命令)
3. [架构说明](#架构说明)
4. [代码规范](#代码规范)
5. [执行约束](#执行约束)
6. [文件修改约束](#文件修改约束)
7. [检查点管理](#检查点管理)

---

## 项目概述

基于 FastAPI 的 MCP (Model Context Protocol) 服务器，提供网络搜索、网页爬取和学术文献搜索功能。使用 Python 3.13+ 构建，推荐使用 `uv` 进行依赖管理。

### 核心组件

| 组件 | 说明 |
|------|------|
| **SerpAPI/Serper** | 带缓存和多 API 密钥轮换的网络搜索 |
| **FireCrawl** | 支持自建服务和云 API 回退的网页爬取 |
| **PaperSearch** | 多平台学术文献聚合搜索 |
| **PatentSearch** | 专利搜索功能 |

---

## 开发命令

### 依赖管理
```bash
uv sync
```

### 启动服务
```bash
# 直接运行
uv run main.py

# 开发模式（热重载）
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 代码检查
```bash
# 语法检查
uv run -m py_compile <文件路径>

# 运行测试
uv run pytest
```

---

## 架构说明

### 目录结构
```
src/
├── main.py              # FastAPI 应用入口
├── api.py               # API 端点定义
├── model.py             # Pydantic 数据模型
├── config.py            # 主配置
├── util.py              # 工具函数（网络搜索、PDF 下载）
├── paper_search/        # 学术文献搜索模块
│   ├── search.py        # 核心搜索逻辑
│   ├── models.py        # Paper 数据模型
│   ├── config.py        # 配置管理
│   ├── platforms/       # 各平台搜索器
│   └── llm.py           # LLM 调用
└── patent_search/       # 专利搜索模块
    ├── search.py        # 核心搜索逻辑
    ├── models.py        # Patent 数据模型
    ├── config.py        # 配置管理
    └── platforms/       # 各平台搜索器
```

### API 端点
| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/serpapi` | POST | 网络搜索 |
| `/api/firecrawl` | POST | 网页爬取 |
| `/api/paper_search` | POST | 学术文献搜索 |
| `/api/patent_search` | POST | 专利搜索 |

### 多阶段处理管道

**PaperSearch 流程:**
1. 平台搜索 → 2. 去重 → 3. 重排序 → 4. DOI 补全 → 5. 开放获取 URL 发现 → 6. 摘要生成

**PatentSearch 流程:**
1. 平台搜索 → 2. 去重 → 3. 重排序 → 4. 摘要生成

---

## 代码规范

### 文件组织
- 单文件代码 ≤ 800 行
- 单函数代码 ≤ 30 行
- 嵌套层级 ≤ 3 层
- 分支数量 ≤ 3 个

### 代码风格
- 符合 PEP 8 规范
- 使用现代化 Python 特性（类型注解、dataclass 等）
- 命名规范：蛇形命名法 (snake_case)
- 禁止硬编码，常量统一管理

### 文档要求
- 模块说明使用中文
- 函数必须包含文档字符串
- 复杂逻辑添加行内注释

### 代码审查
每次修改代码后必须：
1. 运行语法检查
2. 验证类型注解完整性
3. 确认文档字符串完整

---

## 执行约束

### 执行权限
| 命令类型 | 是否需要询问 |
|----------|--------------|
| `uv` 命令 | ❌ 不需要询问 |
| 文件修改 | ✅ 遵守[文件修改约束](#文件修改约束) |
| Git 操作 | ✅ 仅提交 staged 文件 |

### 进度跟踪
使用 TodoWrite 工具实时跟踪任务状态：
- `pending` - 待执行
- `in_progress` - 进行中
- `completed` - 已完成

---

## 文件修改约束

### 禁止直接修改
以下文件由运维/部署团队管理，**禁止 AI 直接修改**：

| 文件 | 说明 |
|------|------|
| `Dockerfile` | 容器构建配置 |
| `docker-compose.yaml` | 容器编排配置 |
| `.claude/settings.local.json` | 本地设置 |

### 提交规则
- 用户自行修改后，如已添加到暂存区（staged），可帮助提交
- 不得直接修改上述文件后提交

---

## 检查点管理

### 检查点文件
- **主文件**: `.claude/plans/checkpoints.md` - 统一检查点跟踪
- **计划文件**: `.claude/plans/YYYY-MM-DD-{name}.md` - 具体计划详情

### 更新规则
**每次完成任务后，必须更新检查点状态：**

1. 在 `checkpoints.md` 中标记检查点为完成 `[x]`
2. 添加完成日期和相关信息

```markdown
- [x] **CP2: 数据模型完成** - Patent 类定义及测试
  - 完成日期: 2025-02-27
  - 文件: `src/patent_search/models.py`
  - Commit: abc1234
```

### 验证清单
每个 Task 完成后必须：
1. ✅ 运行验证命令确认功能正常
2. ✅ 执行 `git commit`
3. ✅ 更新 `checkpoints.md` 检查点清单
4. ✅ 使用 TodoWrite 更新任务状态
5. ✅ 生成测试覆盖率报告

### 新计划模板
在 `checkpoints.md` 中添加新计划：

```markdown
## YYYY-MM-DD-plan-name

**计划文件:** [.claude/plans/YYYY-MM-DD-plan-name.md](.claude/plans/YYYY-MM-DD-plan-name.md)

**目标:** [简述计划目标]

**状态:** 未开始 / 进行中 / 已完成

### 检查点清单

- [ ] **CP1: 检查点名称**
  - 完成日期: YYYY-MM-DD
  - Commit: xxxxxxx
  - 说明: 详细说明

### 相关 Git 提交

| Commit | 日期 | 说明 |
|--------|------|------|
| xxxxxxx | YYYY-MM-DD | 提交说明 |
```

---

## 环境变量参考

### 必需（完整功能需要）
- `SERPAPI_API_KEY` 或 `SERPER_API_KEY` - 网络搜索
- `FIRECRAWL_API_KEY` 或 `SELF_FIRECRAWL_SERVER` - 网页爬取

### 可选（PaperSearch）
- `PAPERSEARCH_FINAL_LIMIT` - 返回结果数（默认：10）
- `PAPERSEARCH_SUMMARY_ENABLED` - 启用 LLM 摘要（默认：true）
- `PAPERSEARCH_LLM_BASEURL` / `PAPERSEARCH_LLM_APIKEY` - 摘要/重排序用的 LLM
- `PAPERSEARCH_RERANK_MODELNAME` - 重排序模型
- `PAPERSEARCH_PLATFORM_LIMITS` - 各平台结果数限制

### 可选（PatentSearch）
- `PATENTSEARCH_FINAL_LIMIT` - 返回结果数（默认：10）
- `PATENTSEARCH_SUMMARY_ENABLED` - 启用 LLM 摘要（默认：true）
- `PATENTSEARCH_LLM_BASEURL` / `PATENTSEARCH_LLM_APIKEY` - 摘要/重排序用的 LLM
- `PATENTSEARCH_RERANK_MODELNAME` - 重排序模型
- `PATENTSEARCH_PLATFORM_LIMITS` - 各平台结果数限制

---

## 测试案例

任何测试案例修改，都要通知 `.claude/test/checkpoints.md` 文件作为记录。