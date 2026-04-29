"""日志初始化"""

from __future__ import annotations

import os
from pathlib import Path

from loguru import logger


def setup_logger(level: str = "INFO", log_file: str = "./logs/agent_system.log"):
    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level=level)
    if log_file:
        path = Path(log_file)
        path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(str(path), level=level, rotation="10 MB", retention="10 days", encoding="utf-8")
    return logger
