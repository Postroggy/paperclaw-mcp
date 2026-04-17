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


def convert_patents_to_v2(patents: list[Patent | None]) -> list[dict]:
    """批量转换 Patent 对象为 v2 API 格式（带容错）

    Args:
        patents: Patent 对象列表，可能包含 None

    Returns:
        v2 API 格式的字典列表，自动跳过无效数据
    """
    results = []

    for patent in patents:
        # 跳过无效数据
        if patent is None:
            logger.warning("跳过无效专利数据（None）")
            continue

        try:
            converted = patent_to_v2_format(patent)
            results.append(converted)
        except Exception as e:
            logger.error(f"转换专利失败: {e}，patent_number={patent.patent_number}")

    return results
