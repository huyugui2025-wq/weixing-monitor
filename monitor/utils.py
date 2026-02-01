"""工具函数"""

import logging
import datetime
from pathlib import Path


def setup_logging(log_level: str = "INFO") -> None:
    """配置日志格式"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def create_file_logger(filepath: str) -> logging.Handler:
    """创建文件日志处理器，用于将聊天记录写入文件"""
    handler = logging.FileHandler(filepath, encoding="utf-8")
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s  %(message)s", datefmt="%H:%M:%S")
    handler.setFormatter(formatter)
    return handler


def default_output_path() -> str:
    """生成默认的输出文件路径"""
    now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"chat_log_{now}.txt"
