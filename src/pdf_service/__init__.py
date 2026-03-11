"""PDF 服务模块 - Markdown 转 PDF

注意：此模块需要 WeasyPrint 及其依赖的 GTK+ 库。
在 Windows 开发环境中可能不可用，但在 Docker 生产环境中可用。
"""

from src.logger import logger
from typing import Optional

# 延迟导入 router，避免在 WeasyPrint 不可用时阻止主服务启动
router: Optional["APIRouter"] = None

def _load_router() -> Optional["APIRouter"]:
    """尝试加载 PDF 服务路由"""
    try:
        from src.pdf_service.api import router
        logger.info("PDF 服务模块加载成功")
        return router
    except (ImportError, OSError) as e:
        logger.warning(f"PDF 服务模块加载失败（可能缺少 GTK+ 库）: {e}")
        logger.warning("PDF 服务在生产环境（Docker）中可用")
        return None

# 尝试加载
router = _load_router()

__all__ = ["router"]
