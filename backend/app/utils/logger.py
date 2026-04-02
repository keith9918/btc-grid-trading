"""
日志配置模块
"""

import sys
from pathlib import Path
from loguru import logger


def setup_logger(log_level: str = "INFO"):
    """配置日志"""

    logger.remove()

    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # 控制台输出
    logger.add(
        sys.stdout,
        format=log_format,
        level=log_level,
        colorize=True,
    )

    # 文件输出
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    logger.add(
        log_dir / "trading.log",
        format=log_format,
        level=log_level,
        rotation="100 MB",
        retention="30 days",
        compression="gz",
        encoding="utf-8",
    )

    logger.add(
        log_dir / "error.log",
        format=log_format,
        level="ERROR",
        rotation="50 MB",
        retention="60 days",
        compression="gz",
        encoding="utf-8",
    )

    logger.info(f"Logger initialized with level: {log_level}")


# 导出logger
__all__ = ["logger", "setup_logger"]
