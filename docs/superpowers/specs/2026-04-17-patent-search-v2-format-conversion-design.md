# 专利搜索 v2 API 数据格式转换设计

**日期:** 2026-04-17
**状态:** 已批准
**作者:** Claude Code
**审查者:** 待审查

---

## 1. 背景与问题

### 1.1 问题描述

`src/api_v2.py` 的专利查询接口调用 `search_patents()` 后，返回的数据格式与 v2 API 定义的 `PatentSearchResultItem` 模型不一致：

1. **平台名称格式不统一**
   - Google Patents 返回 `"GooglePatents"`（驼峰命名）
   - Lens 返回 `"LENS"`（全大写）
   - v2 API 期望 `"google_patents"` 和 `"lens"`（蛇形命名）

2. **返回字段过多**
   - `Patent.to_dict()` 返回 20+ 个字段
   - v2 API 只需要 9 个核心字段

### 1.2 影响范围

- **影响端点:** `/api/v2/patent_search`
- **不影响:** v1 API (`/api/patent_search`)
- **影响模块:** `src/patent_search/`, `src/api_v2.py`

---

## 2. 设计方案

### 2.1 架构设计

在现有架构中添加独立的转换层，位于 `patent_search` 模块内部：

```
api_v2.py (路由层)
    ↓ 调用 search_patents()
patent_search/search.py (搜索逻辑)
    ↓ 返回 list[Patent]
patent_search/converters.py (转换层) ← 新增
    ↓ 转换为 v2 格式
api_v2.py (路由层)
    ↓ 返回 SuccessResponse
客户端
```

**核心原则:**
- **职责分离:** 搜索模块专注搜索逻辑，API 层负责格式适配
- **单向依赖:** API 层依赖搜索模块，搜索模块不依赖 API 层
- **易于测试:** 转换逻辑可独立单元测试

### 2.2 组件设计

#### 2.2.1 新增文件: `src/patent_search/converters.py`

**职责:** 将 `Patent` 对象转换为 v2 API 响应格式

**核心函数:**

```python
def patent_to_v2_format(patent: Patent) -> dict:
    """将 Patent 对象转换为 v2 API 格式

    Args:
        patent: Patent 对象

    Returns:
        符合 PatentSearchResultItem 定义的字典
    """

def convert_patents_to_v2(patents: list[Patent]) -> list[dict]:
    """批量转换专利列表（容错处理）

    Args:
        patents: Patent 对象列表

    Returns:
        v2 格式的字典列表
    """
```

#### 2.2.2 平台名称映射表

```python
PLATFORM_NAME_MAP: dict[str, str] = {
    "GooglePatents": "google_patents",
    "LENS": "lens",
}
```

**设计决策:**
- **已知平台:** 显式映射，保证准确性
- **未知平台:** 保持原样并记录警告日志
- **可扩展性:** 添加新平台时只需更新映射表

#### 2.2.3 字段映射关系

| Patent 字段 | v2 字段 | 处理方式 |
|------------|---------|---------|
| title | title | 直接映射 |
| abstract | abstract | 直接映射 |
| url | url | 直接映射 |
| patent_number | patent_number | 直接映射 |
| assignee | assignee | 直接映射 |
| filing_date | filing_date | 直接映射 |
| publication_date | publication_date | 直接映射 |
| agent_remark | agent_remark | 直接映射 |
| source_platform | source_platform | 通过映射表转换 |

**不包含的字段:** application_number, inventors, priority_date, ipc_codes, cpc_codes, uspc_codes, claims, citations, cited_by, family_members, pdf_url, status, extra

---

## 3. 数据流

### 3.1 完整请求流程

```
1. 客户端 POST /api/v2/patent_search
   {
     "query": "Angiopep-2 LRP1",
     "platforms": ["google_patents", "lens"],
     "limit": 10
   }

2. api_v2.py: patent_search()
   - 验证请求参数
   - 调用 search_patents(query, platforms, limit, ...)

3. search_patents() (search.py)
   - 搜索所有平台
   - 去重
   - LLM 重排序（可选）
   - 生成摘要（可选）
   - 返回 list[Patent]

4. api_v2.py: 调用 convert_patents_to_v2(patents)
   - 遍历 Patent 列表
   - 字段筛选和格式转换
   - 平台名称标准化
   - 返回 list[dict] (v2 格式)

5. 返回 SuccessResponse(data=results)
   {
     "code": 0,
     "msg": "ok",
     "data": [
       {
         "title": "...",
         "abstract": "...",
         "url": "...",
         "patent_number": "...",
         "assignee": "...",
         "filing_date": "...",
         "publication_date": "...",
         "agent_remark": "...",
         "source_platform": "google_patents"
       }
     ]
   }

6. 客户端收到标准 v2 响应
```

---

## 4. 错误处理

### 4.1 未知平台警告

**场景:** 遇到映射表中不存在的平台名称

**处理策略:**
- 使用原始平台名称（不阻断流程）
- 记录警告日志，便于后续维护
- 日志格式: `logger.warning(f"未知平台名称: {patent.source_platform}，请添加到映射表")`

### 4.2 缺失必需字段

**场景:** Patent 对象中某些 v2 必需字段为空

**处理策略:**
- 字符串字段使用空字符串 `""` 作为默认值
- 不抛出异常，保证部分数据也能返回
- 记录警告日志: `logger.warning(f"专利 {patent.patent_number} 缺少 url 字段")`

### 4.3 批量转换容错

**场景:** 转换列表中某一项失败

**处理策略:**
```python
def convert_patents_to_v2(patents: list[Patent]) -> list[dict]:
    """批量转换，容错处理"""
    results = []
    for patent in patents:
        try:
            results.append(patent_to_v2_format(patent))
        except Exception as e:
            logger.error(f"转换专利失败: {e}")
            continue  # 跳过失败的项，不中断整个流程
    return results
```

---

## 5. 实施计划

### 5.1 变更文件

1. **新增:** `src/patent_search/converters.py` - 转换逻辑实现
2. **修改:** `src/api_v2.py` - 集成转换函数
3. **新增:** `tests/patent_search/test_converters.py` - 单元测试

### 5.2 实施步骤

**Step 1: 创建转换模块**
- 实现 `patent_to_v2_format()` 函数
- 实现 `convert_patents_to_v2()` 批量转换函数
- 添加平台名称映射表

**Step 2: 修改 API 层**
- 在 `api_v2.py` 中导入转换函数
- 在 `patent_search()` 路由中调用 `convert_patents_to_v2()`
- 验证返回格式符合 v2 标准

**Step 3: 编写测试**
- 单元测试：覆盖所有转换场景
- 集成测试：验证端到端流程

**Step 4: 验证**
- 运行单元测试
- 手动测试 `/api/v2/patent_search` 端点
- 验证 v1 API 不受影响

### 5.3 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 转换逻辑错误 | v2 API 返回错误格式 | 完善单元测试覆盖 |
| 性能影响 | 转换耗时增加 | 转换操作轻量，影响可忽略 |
| 未知平台处理 | source_platform 格式不一致 | 记录警告日志，便于后续修复 |

**总体风险:** 低风险
- 仅影响 v2 API，v1 API 不受影响
- 可快速回滚（移除转换调用）
- 搜索模块接口不变，向后兼容

---

## 6. 测试策略

### 6.1 单元测试

**测试文件:** `tests/patent_search/test_converters.py`

**测试用例:**

1. **已知平台转换测试**
   - 输入: `source_platform="GooglePatents"` → 验证输出: `"google_patents"`
   - 输入: `source_platform="LENS"` → 验证输出: `"lens"`

2. **未知平台处理测试**
   - 输入: `source_platform="UnknownPlatform"` → 验证输出: `"UnknownPlatform"`
   - 验证: 警告日志被记录

3. **完整字段映射测试**
   - 创建包含所有字段的 Patent 对象
   - 验证输出字典包含所有 9 个 v2 字段
   - 验证每个字段的值正确传递

4. **缺失字段处理测试**
   - 创建 Patent 对象，某些字段为空字符串
   - 验证输出字典对应字段为空字符串
   - 验证不抛出异常

5. **批量转换容错测试**
   - 输入: 包含正常和异常对象的列表
   - 验证: 正常对象被正确转换
   - 验证: 异常对象被跳过，不中断流程
   - 验证: 错误被记录到日志

### 6.2 集成测试

**测试端点:** `/api/v2/patent_search`

**测试用例:**

1. **响应格式验证**
   - 发送请求
   - 验证响应结构符合 v2 标准 `{code, msg, data}`
   - 验证 data 为字典对象（而非列表）

2. **平台名称格式验证**
   - 请求包含 Google Patents 平台
   - 验证响应中 `source_platform` 为 `"google_patents"`
   - 请求包含 Lens 平台
   - 验证响应中 `source_platform` 为 `"lens"`

3. **字段完整性验证**
   - 验证每个结果项包含所有 9 个必需字段
   - 验证不包含额外字段（如 application_number, inventors）

---

## 7. 扩展性考虑

### 7.1 添加新平台

当需要支持新的专利搜索平台时：

1. 在 `PLATFORM_NAME_MAP` 中添加映射
   ```python
   PLATFORM_NAME_MAP: dict[str, str] = {
       "GooglePatents": "google_patents",
       "LENS": "lens",
       "EspaceNet": "espace_net",  # 新平台
   }
   ```

2. 实现平台搜索器（在 `src/patent_search/platforms/` 中）
3. 确保搜索器返回的 `source_platform` 字段与映射表键名一致

### 7.2 字段扩展

如果未来 v2 API 需要更多字段：

1. 在 `PatentSearchResultItem` 模型中添加字段定义
2. 在 `patent_to_v2_format()` 函数中添加映射逻辑
3. 更新测试用例

---

## 8. 维护指南

### 8.1 日常维护

- **监控日志:** 定期检查未知平台警告，及时更新映射表
- **性能监控:** 关注转换耗时，如需要可优化批量转换逻辑

### 8.2 故障排查

**问题:** v2 API 返回的平台名称格式不一致

**排查步骤:**
1. 检查 `PLATFORM_NAME_MAP` 是否包含该平台
2. 检查平台搜索器返回的 `source_platform` 字段
3. 验证转换函数是否正确调用

**问题:** 转换失败导致无结果返回

**排查步骤:**
1. 检查应用日志中的错误信息
2. 验证 Patent 对象是否包含必需字段
3. 单步调试转换函数逻辑

---

## 9. 变更历史

| 日期 | 版本 | 变更说明 | 作者 |
|------|------|---------|------|
| 2026-04-17 | 1.0 | 初始设计 | Claude Code |

---

## 10. 审批记录

| 角色 | 姓名 | 日期 | 状态 |
|------|------|------|------|
| 设计者 | Claude Code | 2026-04-17 | ✅ 已完成 |
| 审查者 | - | - | ⏳ 待审查 |
| 批准者 | 用户 | 2026-04-17 | ✅ 已批准 |
