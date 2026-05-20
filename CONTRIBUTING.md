# Contributing to AI4S Web Search MCP

感谢你愿意为本项目贡献！以下是参与指南。

## 开发环境搭建

```bash
# 1. Fork 并克隆仓库
git clone https://github.com/your-username/ai4s-web-search.git
cd ai4s-web-search

# 2. 安装依赖（含开发工具）
uv sync

# 国内用户可配置镜像加速（不影响其他贡献者）
# uv sync --index-url https://pypi.tuna.tsinghua.edu.cn/simple

# 3. 复制环境变量模板
cp .env.example .env
# 编辑 .env 填入你的 API Keys
```

## 提交代码

1. 从 `dev` 分支创建特性分支：
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. 编写代码，确保通过以下检查：
   ```bash
   uv run -m py_compile <修改的文件>   # 语法检查
   uv run pytest                        # 运行测试
   ```
3. 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/)：
   ```
   feat: add Crossref platform support
   fix: handle empty abstract in PubMed response
   docs: update configuration reference
   ```
4. 推送分支并开启 Pull Request，目标分支为 `dev`。

## 代码规范

- 遵循 PEP 8，使用 `ruff` 进行格式检查
- 函数必须包含 docstring
- 类型注解必须完整
- 单文件不超过 800 行，单函数不超过 30 行

## 新增平台适配器

在 `src/paper_search/platforms/` 或 `src/patent_search/platforms/` 下新建文件，实现统一接口，并在对应的 `search.py` 中注册。

## 报告 Bug

请使用 [Bug Report](.github/ISSUE_TEMPLATE/bug_report.md) 模板提交 Issue，附上复现步骤和错误日志。

## 许可证

提交 PR 即表示你同意将贡献以 [AGPL-3.0](LICENSE) 协议授权给本项目。
