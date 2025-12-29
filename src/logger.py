import sys
from pathlib import Path

from loguru import logger

# 移除默认的日志处理器
logger.remove()

# 添加标准输出日志处理器
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True,
)

# 创建日志目录
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# 添加文件日志处理器
logger.add(
    log_dir / "app.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    level="DEBUG",
    rotation="10 MB",
    retention="10 days",
    compression="zip",
)

# 添加错误日志处理器
logger.add(
    log_dir / "err.log",
    format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
    level="ERROR",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
)

# 导出配置好的logger
__all__ = ["logger"]
