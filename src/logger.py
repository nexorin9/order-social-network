"""
日志模块
支持分析过程的详细日志记录
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from .config import get_log_level, get_log_format

# 全局日志字典，缓存已创建的logger实例
_loggers: dict = {}

# 日志文件路径（可选）
_log_file_path: Optional[Path] = None


def setup_logger(
    name: str = "order_social_network",
    level: Optional[str] = None,
    log_format: Optional[str] = None,
    log_file: Optional[Path] = None,
) -> logging.Logger:
    """
    配置日志记录器

    Args:
        name: logger名称，默认 "order_social_network"
        level: 日志级别，默认从配置读取
        log_format: 日志格式，默认从配置读取
        log_file: 日志文件路径，如果提供则同时写入文件

    Returns:
        配置好的logger实例
    """
    global _log_file_path

    # 如果已存在直接返回
    if name in _loggers:
        return _loggers[name]

    # 获取日志级别
    if level is None:
        level = get_log_level()

    # 获取日志格式
    if log_format is None:
        log_format = get_log_format()

    # 创建logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 避免重复添加handler
    if logger.handlers:
        return logger

    # 控制台handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 设置格式
    formatter = logging.Formatter(log_format)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 如果提供了日志文件路径，添加文件handler
    if log_file is not None:
        _log_file_path = log_file
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(getattr(logging, level.upper(), logging.INFO))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    # 避免logger向上传播到root logger
    logger.propagate = False

    # 缓存
    _loggers[name] = logger

    return logger


def get_logger(name: str = "order_social_network") -> logging.Logger:
    """
    获取logger实例

    如果该logger尚未创建，先创建并配置

    Args:
        name: logger名称

    Returns:
        logger实例
    """
    if name not in _loggers:
        return setup_logger(name)
    return _loggers[name]


def set_log_level(level: str) -> None:
    """
    动态设置日志级别

    Args:
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    level_upper = level.upper()
    for logger in _loggers.values():
        logger.setLevel(getattr(logging, level_upper, logging.INFO))
        for handler in logger.handlers:
            handler.setLevel(getattr(logging, level_upper, logging.INFO))


def add_log_file(log_file: Path) -> None:
    """
    为所有已存在的logger添加文件handler

    Args:
        log_file: 日志文件路径
    """
    global _log_file_path
    _log_file_path = log_file

    log_format = get_log_format()
    formatter = logging.Formatter(log_format)

    for logger in _loggers.values():
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)


def get_log_file_path() -> Optional[Path]:
    """获取当前日志文件路径"""
    return _log_file_path
