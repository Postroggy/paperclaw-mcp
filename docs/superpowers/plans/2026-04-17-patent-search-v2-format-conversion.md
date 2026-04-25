# 专利搜索 v2 API 数据格式转换实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-step. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 添加数据格式转换层，将 Patent 对象转换为 v2 API 需要的格式，解决平台名称不统一和返回字段过多的问题

**Architecture:** 在 `patent_search` 模块中添加独立的转换层 `converters.py`，包含平台名称映射和字段筛选逻辑。API 层调用转换函数，搜索模块保持不变，实现职责分离。

**Tech Stack:** Python 3.13, Pydantic, pytest, loguru

---

## 文件结构

**新增文件：**
- `src/patent_search/converters.py` - 转换逻辑（平台名称映射、字段筛选、批量转换容错）
- `tests/patent_search/test_converters.py` - 单元测试

**修改文件：**
- `src/api_v2.py` - 导入并调用转换函数（约第 244-251 行）

**不修改：**
- `src/patent_search/search.py` - 搜索逻辑保持不变
- `src/patent_search/models.py` - Patent 模型保持不变
- `/api/patent_search` (v1) - v1 API 不受影响

---

## Task 1: 创建测试文件结构并编写已知平台转换测试

**Files:**
- Create: `tests/patent_search/test_converters.py`
- Create: `tests/patent_search/__init__.py` (如果不存在)

- [ ] **Step 1: 创建测试目录结构**

```bash
# 创建测试目录
mkdir -p tests/patent_search

# 创建 __init__.py 确保测试可被发现
touch tests/patent_search/__init__.py
```

- [ ] **Step 2: 编写已知平台转换测试（GooglePatents → google_patents）**

```python
# tests/patent_search/test_converters.py

import pytest
from src.patent_search.models import Patent


def test_convert_google_patents_platform_name():
    """测试 GooglePatents 平台名称转换为 google_patents"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Test Patent",
        abstract="Test Abstract",
        patent_number="US12345",
        url="https://example.com/patent/123",
        source_platform="GooglePatents",
    )

    result = patent_to_v2_format(patent)

    assert result["source_platform"] == "google_patents"
    assert result["title"] == "Test Patent"
    assert result["abstract"] == "Test Abstract"
```

- [ ] **Step 3: 运行测试验证失败（函数尚未实现）**

```bash
uv run pytest tests/patent_search/test_converters.py::test_convert_google_patents_platform_name -v
```

Expected output: `ImportError: cannot import name 'patent_to_v2_format' from 'src.patent_search.converters'`

- [ ] **Step 4: 提交测试框架**

```bash
git add tests/patent_search/
git commit -m "test: 添加专利转换模块测试框架"
```

---

## Task 2: 实现基本转换函数和平台名称映射

**Files:**
- Create: `src/patent_search/converters.py`

- [ ] **Step 1: 创建 converters.py 并实现平台名称映射表**

```python
# src/patent_search/converters.py

"""Patent 对象转换为 v2 API 格式"""

from __future__ import annotations

from loguru import logger

from src.patent_search.models import Patent

# 平台名称映射表：驼峰/大写 → 蛇形命名
PLATFORM_NAME_MAP: dict[str, str] = {
    "GooglePatents": "google_patents",
    "LENS": "lens",
}


def patent_to_v2_format(patent: Patent) -> dict:
    """将 Patent 对象转换为 v2 API 格式

    Args:
        patent: Patent 对象

    Returns:
        符合 PatentSearchResultItem 定义的字典，包含 9 个字段：
        title, abstract, url, patent_number, assignee,
        filing_date, publication_date, agent_remark, source_platform
    """
    # 平台名称标准化
    platform = PLATFORM_NAME_MAP.get(
        patent.source_platform,
        patent.source_platform,
    )

    # 记录未知平台警告
    if patent.source_platform not in PLATFORM_NAME_MAP:
        logger.warning(
            f"未知平台名称: {patent.source_platform}，请添加到映射表"
        )

    # 提取 v2 需要的 9 个字段
    return {
        "title": patent.title,
        "abstract": patent.abstract,
        "url": patent.url,
        "patent_number": patent.patent_number,
        "assignee": patent.assignee,
        "filing_date": patent.filing_date,
        "publication_date": patent.publication_date,
        "agent_remark": patent.agent_remark,
        "source_platform": platform,
    }
```

- [ ] **Step 2: 运行测试验证通过**

```bash
uv run pytest tests/patent_search/test_converters.py::test_convert_google_patents_platform_name -v
```

Expected output: `PASSED`

- [ ] **Step 3: 提交基本转换实现**

```bash
git add src/patent_search/converters.py
git commit -m "feat: 实现专利到 v2 格式的基本转换函数

- 添加平台名称映射表（GooglePatents → google_patents）
- 实现 patent_to_v2_format() 函数
- 支持 9 个核心字段的提取
- 未知平台记录警告日志"
```

---

## Task 3: 编写并测试 LENS 平台名称转换

**Files:**
- Modify: `tests/patent_search/test_converters.py`

- [ ] **Step 1: 添加 LENS 平台转换测试**

```python
# 在 tests/patent_search/test_converters.py 末尾添加

def test_convert_lens_platform_name():
    """测试 LENS 平台名称转换为 lens"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="LENS Patent",
        abstract="LENS Abstract",
        patent_number="EP67890",
        url="https://lens.org/patent/67890",
        source_platform="LENS",
    )

    result = patent_to_v2_format(patent)

    assert result["source_platform"] == "lens"
    assert result["patent_number"] == "EP67890"
```

- [ ] **Step 2: 运行测试验证通过**

```bash
uv run pytest tests/patent_search/test_converters.py::test_convert_lens_platform_name -v
```

Expected output: `PASSED`

- [ ] **Step 3: 提交 LENS 平台测试**

```bash
git add tests/patent_search/test_converters.py
git commit -m "test: 添加 LENS 平台名称转换测试用例"
```

---

## Task 4: 编写并测试未知平台处理

**Files:**
- Modify: `tests/patent_search/test_converters.py`

- [ ] **Step 1: 添加未知平台处理测试**

```python
# 在 tests/patent_search/test_converters.py 末尾添加

def test_unknown_platform_unchanged():
    """测试未知平台名称保持原样并记录警告"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Unknown Platform Patent",
        abstract="Unknown Abstract",
        patent_number="CN99999",
        url="https://unknown.com/patent/99999",
        source_platform="UnknownPlatform",
    )

    result = patent_to_v2_format(patent)

    # 验证未知平台保持原样
    assert result["source_platform"] == "UnknownPlatform"
    # 验证其他字段正常转换
    assert result["title"] == "Unknown Platform Patent"
    assert result["patent_number"] == "CN99999"
```

- [ ] **Step 2: 运行测试验证通过**

```bash
uv run pytest tests/patent_search/test_converters.py::test_unknown_platform_unchanged -v
```

Expected output: `PASSED`（可能有警告日志输出）

- [ ] **Step 3: 提交未知平台测试**

```bash
git add tests/patent_search/test_converters.py
git commit -m "test: 添加未知平台处理测试用例"
```

---

## Task 5: 编写完整字段映射测试

**Files:**
- Modify: `tests/patent_search/test_converters.py`

- [ ] **Step 1: 添加完整字段映射测试**

```python
# 在 tests/patent_search/test_converters.py 末尾添加

def test_all_fields_mapped_correctly():
    """测试所有 9 个 v2 字段正确映射"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Complete Patent Title",
        abstract="Complete patent abstract text",
        url="https://example.com/patent/complete",
        patent_number="US11111",
        assignee="Example Corporation",
        filing_date="2020-01-15",
        publication_date="2021-03-20",
        agent_remark="AI generated summary",
        source_platform="GooglePatents",
    )

    result = patent_to_v2_format(patent)

    # 验证所有 9 个字段
    assert result["title"] == "Complete Patent Title"
    assert result["abstract"] == "Complete patent abstract text"
    assert result["url"] == "https://example.com/patent/complete"
    assert result["patent_number"] == "US11111"
    assert result["assignee"] == "Example Corporation"
    assert result["filing_date"] == "2020-01-15"
    assert result["publication_date"] == "2021-03-20"
    assert result["agent_remark"] == "AI generated summary"
    assert result["source_platform"] == "google_patents"

    # 验证只包含 9 个字段，不包含额外字段
    assert len(result) == 9
    assert "application_number" not in result
    assert "inventors" not in result
    assert "priority_date" not in result
```

- [ ] **Step 2: 运行测试验证通过**

```bash
uv run pytest tests/patent_search/test_converters.py::test_all_fields_mapped_correctly -v
```

Expected output: `PASSED`

- [ ] **Step 3: 提交字段映射测试**

```bash
git add tests/patent_search/test_converters.py
git commit -m "test: 添加完整字段映射测试用例

- 验证所有 9 个 v2 字段正确传递
- 验证不包含额外字段（application_number, inventors 等）"
```

---

## Task 6: 编写缺失字段处理测试

**Files:**
- Modify: `tests/patent_search/test_converters.py`

- [ ] **Step 1: 添加缺失字段处理测试**

```python
# 在 tests/patent_search/test_converters.py 末尾添加

def test_missing_fields_default_to_empty_string():
    """测试缺失字段默认为空字符串，不抛出异常"""
    from src.patent_search.converters import patent_to_v2_format

    patent = Patent(
        title="Minimal Patent",
        abstract="",
        url="",
        patent_number="",
        assignee="",
        filing_date="",
        publication_date="",
        agent_remark="",
        source_platform="GooglePatents",
    )

    result = patent_to_v2_format(patent)

    # 验证所有字段都存在，空字段使用空字符串
    assert result["title"] == "Minimal Patent"
    assert result["abstract"] == ""
    assert result["url"] == ""
    assert result["patent_number"] == ""
    assert result["assignee"] == ""
    assert result["filing_date"] == ""
    assert result["publication_date"] == ""
    assert result["agent_remark"] == ""
    assert result["source_platform"] == "google_patents"
```

- [ ] **Step 2: 运行测试验证通过**

```bash
uv run pytest tests/patent_search/test_converters.py::test_missing_fields_default_to_empty_string -v
```

Expected output: `PASSED`

- [ ] **Step 3: 提交缺失字段测试**

```bash
git add tests/patent_search/test_converters.py
git commit -m "test: 添加缺失字段处理测试用例"
```

---

## Task 7: 编写批量转换容错测试

**Files:**
- Modify: `src/patent_search/converters.py`
- Modify: `tests/patent_search/test_converters.py`

- [ ] **Step 1: 添加批量转换容错测试**

```python
# 在 tests/patent_search/test_converters.py 末尾添加

def test_batch_conversion_with_fault_tolerance():
    """测试批量转换时单个失败不中断整个流程"""
    from src.patent_search.converters import convert_patents_to_v2

    # 创建测试数据：包含正常和异常专利
    normal_patent = Patent(
        title="Normal Patent",
        abstract="Normal Abstract",
        patent_number="US12345",
        url="https://example.com/1",
        source_platform="GooglePatents",
    )

    # 创建一个会导致转换失败的场景（通过 monkey patch 模拟）
    def failing_converter(p):
        if p.patent_number == "FAIL":
            raise ValueError("Simulated conversion failure")
        from src.patent_search.converters import patent_to_v2_format
        return patent_to_v2_format(p)

    failing_patent = Patent(
        title="Failing Patent",
        abstract="Failing Abstract",
        patent_number="FAIL",
        url="https://example.com/fail",
        source_platform="LENS",
    )

    patents = [normal_patent, failing_patent]

    # 临时替换转换函数以模拟失败
    import src.patent_search.converters as converters_module
    original_func = converters_module.patent_to_v2_format
    converters_module.patent_to_v2_format = failing_converter

    try:
        results = convert_patents_to_v2(patents)

        # 验证：正常专利被转换，失败专利被跳过
        assert len(results) == 1
        assert results[0]["patent_number"] == "US12345"
        assert results[0]["source_platform"] == "google_patents"
    finally:
        # 恢复原始函数
        converters_module.patent_to_v2_format = original_func


def test_batch_conversion_empty_list():
    """测试空列表批量转换"""
    from src.patent_search.converters import convert_patents_to_v2

    results = convert_patents_to_v2([])

    assert results == []


def test_batch_conversion_multiple_patents():
    """测试多个专利批量转换"""
    from src.patent_search.converters import convert_patents_to_v2

    patents = [
        Patent(
            title=f"Patent {i}",
            abstract=f"Abstract {i}",
            patent_number=f"US{i}",
            url=f"https://example.com/{i}",
            source_platform="GooglePatents" if i % 2 == 0 else "LENS",
        )
        for i in range(1, 6)
    ]

    results = convert_patents_to_v2(patents)

    # 验证所有专利都被转换
    assert len(results) == 5
    # 验证平台名称正确转换
    assert results[0]["source_platform"] == "lens"  # i=1 (LENS)
    assert results[1]["source_platform"] == "google_patents"  # i=2 (GooglePatents)
```

- [ ] **Step 2: 运行测试验证失败（批量转换函数尚未实现）**

```bash
uv run pytest tests/patent_search/test_converters.py::test_batch_conversion_with_fault_tolerance -v
```

Expected output: `ImportError: cannot import name 'convert_patents_to_v2'`

- [ ] **Step 3: 实现批量转换函数**

```python
# 在 src/patent_search/converters.py 末尾添加

def convert_patents_to_v2(patents: list[Patent]) -> list[dict]:
    """批量转换专利列表（容错处理）

    Args:
        patents: Patent 对象列表

    Returns:
        v2 格式的字典列表。转换失败的项会被跳过，
        不会中断整个流程。

    错误处理：
        - 单个专利转换失败时，记录错误日志并跳过
        - 确保部分数据也能返回
    """
    results = []
    for patent in patents:
        try:
            results.append(patent_to_v2_format(patent))
        except Exception as e:
            logger.error(f"转换专利失败: {e}")
            continue  # 跳过失败的项，不中断整个流程
    return results
```

- [ ] **Step 4: 运行测试验证通过**

```bash
uv run pytest tests/patent_search/test_converters.py::test_batch_conversion_with_fault_tolerance -v
uv run pytest tests/patent_search/test_converters.py::test_batch_conversion_empty_list -v
uv run pytest tests/patent_search/test_converters.py::test_batch_conversion_multiple_patents -v
```

Expected output: 全部 `PASSED`

- [ ] **Step 5: 提交批量转换实现**

```bash
git add src/patent_search/converters.py tests/patent_search/test_converters.py
git commit -m "feat: 实现批量专利转换函数（容错处理）

- 添加 convert_patents_to_v2() 函数
- 单个转换失败不中断整个流程
- 添加批量转换测试用例（容错、空列表、多专利）"
```

---

## Task 8: 集成转换函数到 API 层

**Files:**
- Modify: `src/api_v2.py`

- [ ] **Step 1: 添加转换函数导入**

```python
# 在 src/api_v2.py 顶部的导入部分添加（约第 13 行后）

from src.patent_search import search_patents
from src.patent_search.converters import convert_patents_to_v2  # 新增
```

- [ ] **Step 2: 修改 patent_search 路由调用转换函数**

```python
# 在 src/api_v2.py 的 patent_search 函数中（约第 244-251 行）

async def patent_search(request: PatentSearchRequest) -> V2Response:
    """执行专利搜索并返回标准格式响应"""
    if not Config.PATENTSEARCH_ENABLED:
        raise V2APIError(
            code=ErrorCode.FEATURE_DISABLED,
            msg=ERROR_MESSAGES[ErrorCode.FEATURE_DISABLED],
        )

    logger.info(
        "向 PatentSearch 发送请求: query_len={} platforms={} limit={} rerank={} summary={}",
        len(request.query),
        request.platforms,
        request.limit,
        request.enable_rerank,
        request.enable_summary,
    )

    # 1. 调用搜索函数
    patents = await search_patents(
        query=request.query,
        platforms=request.platforms,
        limit=request.limit,
        enable_rerank=request.enable_rerank,
        enable_summary=request.enable_summary,
    )

    # 2. 转换为 v2 格式（新增）
    results = convert_patents_to_v2(patents)

    return SuccessResponse(data=results)
```

- [ ] **Step 3: 运行语法检查**

```bash
uv run -m py_compile src/api_v2.py
```

Expected output: 无错误

- [ ] **Step 4: 提交 API 层集成**

```bash
git add src/api_v2.py
git commit -m "feat: 集成数据转换层到 v2 API

- 导入 convert_patents_to_v2 函数
- 在 patent_search 路由中调用转换函数
- 返回符合 v2 标准的格式（9 个字段）"
```

---

## Task 9: 编写集成测试

**Files:**
- Create: `tests/integration/test_patent_search_v2_api.py`
- Create: `tests/integration/__init__.py` (如果不存在)

- [ ] **Step 1: 创建集成测试目录和文件**

```bash
mkdir -p tests/integration
touch tests/integration/__init__.py
```

- [ ] **Step 2: 编写集成测试**

```python
# tests/integration/test_patent_search_v2_api.py

"""专利搜索 v2 API 集成测试"""

import pytest
from httpx import AsyncClient
from src.main import app


@pytest.mark.asyncio
async def test_patent_search_v2_response_format():
    """测试 v2 API 响应格式符合标准"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post(
            "/api/v2/patent_search",
            json={
                "query": "test",
                "platforms": ["google_patents"],
                "limit": 2,
                "enable_rerank": False,
                "enable_summary": False,
            },
        )

    # 验证响应结构
    assert response.status_code == 200
    data = response.json()

    # 验证 v2 标准响应格式
    assert "code" in data
    assert "msg" in data
    assert "data" in data
    assert data["code"] == 0
    assert data["msg"] == "ok"

    # 验证 data 是列表
    assert isinstance(data["data"], list)


@pytest.mark.asyncio
async def test_patent_search_v2_platform_name_format():
    """测试 v2 API 返回的平台名称为蛇形命名"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post(
            "/api/v2/patent_search",
            json={
                "query": "Angiopep-2",
                "platforms": ["google_patents"],
                "limit": 1,
                "enable_rerank": False,
                "enable_summary": False,
            },
        )

    assert response.status_code == 200
    data = response.json()

    # 如果有结果，验证平台名称格式
    if data["data"]:
        first_result = data["data"][0]
        assert "source_platform" in first_result
        # 验证是蛇形命名
        assert first_result["source_platform"] == "google_patents"


@pytest.mark.asyncio
async def test_patent_search_v2_field_completeness():
    """测试 v2 API 返回的字段完整性（只包含 9 个必需字段）"""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post(
            "/api/v2/patent_search",
            json={
                "query": "test",
                "platforms": ["google_patents"],
                "limit": 1,
                "enable_rerank": False,
                "enable_summary": False,
            },
        )

    assert response.status_code == 200
    data = response.json()

    if data["data"]:
        first_result = data["data"][0]

        # 验证包含所有 9 个必需字段
        required_fields = {
            "title",
            "abstract",
            "url",
            "patent_number",
            "assignee",
            "filing_date",
            "publication_date",
            "agent_remark",
            "source_platform",
        }
        assert set(first_result.keys()) == required_fields

        # 验证不包含额外字段
        assert "application_number" not in first_result
        assert "inventors" not in first_result
        assert "priority_date" not in first_result
```

- [ ] **Step 3: 提交集成测试**

```bash
git add tests/integration/
git commit -m "test: 添加专利搜索 v2 API 集成测试

- 测试响应格式符合 v2 标准 {code, msg, data}
- 测试平台名称为蛇形命名
- 测试字段完整性（只包含 9 个必需字段）"
```

---

## Task 10: 运行全部测试并验证

- [ ] **Step 1: 运行所有单元测试**

```bash
uv run pytest tests/patent_search/test_converters.py -v
```

Expected output: 所有测试 PASSED（约 8-9 个测试）

- [ ] **Step 2: 运行所有集成测试**

```bash
uv run pytest tests/integration/test_patent_search_v2_api.py -v
```

Expected output: 所有测试 PASSED（3 个测试）

- [ ] **Step 3: 运行完整测试套件**

```bash
uv run pytest tests/ -v
```

Expected output: 无新增失败测试

- [ ] **Step 4: 语法检查**

```bash
uv run -m py_compile src/patent_search/converters.py src/api_v2.py
```

Expected output: 无错误

- [ ] **Step 5: 提交最终验证**

```bash
git add .
git commit -m "test: 验证所有测试通过

- 单元测试：8 个测试用例全部通过
- 集成测试：3 个测试用例全部通过
- 语法检查：无错误"
```

---

## Task 11: 更新检查点和文档

- [ ] **Step 1: 更新检查点文件**

```bash
# 创建或更新检查点文件
cat >> .claude/plans/checkpoints.md << 'EOF'

## 2026-04-17-patent-search-v2-format-conversion

**计划文件:** [docs/superpowers/plans/2026-04-17-patent-search-v2-format-conversion.md](docs/superpowers/plans/2026-04-17-patent-search-v2-format-conversion.md)

**目标:** 添加数据格式转换层，解决平台名称不统一和返回字段过多的问题

**状态:** 已完成

### 检查点清单

- [x] **CP1: 转换模块实现** - converters.py 创建并测试
  - 完成日期: 2026-04-17
  - 文件: src/patent_search/converters.py
  - 功能: 平台名称映射、字段筛选、批量转换容错

- [x] **CP2: API 层集成** - api_v2.py 调用转换函数
  - 完成日期: 2026-04-17
  - 文件: src/api_v2.py
  - 功能: 导入并调用 convert_patents_to_v2()

- [x] **CP3: 测试覆盖** - 单元测试和集成测试
  - 完成日期: 2026-04-17
  - 测试: 8 个单元测试 + 3 个集成测试

### 相关 Git 提交

查看提交历史：
```bash
git log --oneline --grep="feat:\|test:" HEAD~11..HEAD
```

EOF
```

- [ ] **Step 2: 提交检查点更新**

```bash
git add .claude/plans/checkpoints.md
git commit -m "docs: 更新检查点 - 数据格式转换层已完成"
```

---

## 完成标准

所有任务完成后，应该满足以下标准：

✅ **功能完整性**
- `converters.py` 实现平台名称映射和字段筛选
- `api_v2.py` 集成转换函数
- v2 API 返回符合 `PatentSearchResultItem` 的格式（9 个字段）
- 平台名称为蛇形命名（google_patents, lens）

✅ **测试覆盖**
- 单元测试：至少 8 个测试用例
- 集成测试：至少 3 个测试用例
- 所有测试通过

✅ **向后兼容**
- v1 API (`/api/patent_search`) 不受影响
- 搜索模块接口保持不变

✅ **代码质量**
- 语法检查通过
- 遵循 PEP 8 规范
- 类型注解完整
- 文档字符串完整

---

## 风险缓解

如果遇到问题：

1. **测试失败**：检查导入路径、函数签名、字段名称是否一致
2. **API 返回错误格式**：验证转换函数是否被正确调用
3. **性能影响**：转换操作是轻量级字段提取，性能影响可忽略
4. **类型错误**：确保 `search_patents()` 返回 `list[Patent]` 而非 `list[dict]`

---

## 提交历史

预计产生以下 commit：

1. `test: 添加专利转换模块测试框架`
2. `feat: 实现专利到 v2 格式的基本转换函数`
3. `test: 添加 LENS 平台名称转换测试用例`
4. `test: 添加未知平台处理测试用例`
5. `test: 添加完整字段映射测试用例`
6. `test: 添加缺失字段处理测试用例`
7. `feat: 实现批量专利转换函数（容错处理）`
8. `feat: 集成数据转换层到 v2 API`
9. `test: 添加专利搜索 v2 API 集成测试`
10. `test: 验证所有测试通过`
11. `docs: 更新检查点 - 数据格式转换层已完成`

---

**总计：** 11 个任务，约 35-40 个步骤，预计耗时 1.5-2 小时
