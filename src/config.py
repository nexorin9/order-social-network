"""
配置管理模块
管理LLM API密钥、默认参数、日志配置等
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# .env 文件路径
ENV_PATH = PROJECT_ROOT / ".env"

# 默认配置
DEFAULT_CONFIG: Dict[str, Any] = {
    "OPENAI_API_KEY": "",
    "MODEL_NAME": "gpt-3.5-turbo",
    "API_BASE": "https://api.openai.com/v1",
    "API_TIMEOUT": 60,
    "LOG_LEVEL": "INFO",
    "LOG_FORMAT": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "MIN_CO_OCCURRENCE": 2,
    "DEFAULT_OUTPUT_FORMAT": "text",
    "MAX_REPORT_TOKENS": 500,
    "ENABLE_RICH_OUTPUT": True,
    "NETWORK_DENSITY_THRESHOLD": 0.1,
    "ANOMALY_RISK_THRESHOLD": 50,
}


def load_env() -> None:
    """
    从 .env 文件加载环境变量
    如果 .env 文件不存在，静默跳过
    """
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH)


def get_config(key: Optional[str] = None, default: Any = None) -> Any:
    """
    获取配置项

    Args:
        key: 配置项名称，如果为None则返回所有配置
        default: 当配置项不存在时返回的默认值

    Returns:
        配置值或所有配置字典
    """
    load_env()

    if key is None:
        # 返回所有配置
        config = DEFAULT_CONFIG.copy()
        for k in config:
            env_val = os.environ.get(k)
            if env_val is not None:
                # 类型转换
                if isinstance(config[k], bool):
                    config[k] = env_val.lower() in ("true", "1", "yes")
                elif isinstance(config[k], int):
                    try:
                        config[k] = int(env_val)
                    except ValueError:
                        pass
                elif isinstance(config[k], float):
                    try:
                        config[k] = float(env_val)
                    except ValueError:
                        pass
        return config

    # 返回单个配置项
    if key in os.environ:
        env_val = os.environ[key]
        if key in DEFAULT_CONFIG:
            default_type = type(DEFAULT_CONFIG[key])
            if default_type is bool:
                return env_val.lower() in ("true", "1", "yes")
            elif default_type is int:
                try:
                    return int(env_val)
                except ValueError:
                    return default
            elif default_type is float:
                try:
                    return float(env_val)
                except ValueError:
                    return default
        return env_val

    return DEFAULT_CONFIG.get(key, default)


def set_config(key: str, value: Any) -> None:
    """
    设置配置项（仅影响当前进程的环境变量）

    Args:
        key: 配置项名称
        value: 配置值
    """
    os.environ[key] = str(value)


def get_api_key() -> str:
    """获取 OpenAI API 密钥"""
    return get_config("OPENAI_API_KEY", "")


def get_model_name() -> str:
    """获取模型名称"""
    return get_config("MODEL_NAME", "gpt-3.5-turbo")


def get_api_base() -> str:
    """获取 API Base URL"""
    return get_config("API_BASE", "https://api.openai.com/v1")


def get_log_level() -> str:
    """获取日志级别"""
    return get_config("LOG_LEVEL", "INFO")


def get_log_format() -> str:
    """获取日志格式"""
    return get_config(
        "LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


def get_min_co_occurrence() -> int:
    """获取最小共现次数阈值"""
    return get_config("MIN_CO_OCCURRENCE", 2)


def get_default_output_format() -> str:
    """获取默认输出格式"""
    return get_config("DEFAULT_OUTPUT_FORMAT", "text")


def get_max_report_tokens() -> int:
    """获取报告最大 Token 数"""
    return get_config("MAX_REPORT_TOKENS", 500)


def is_rich_output_enabled() -> bool:
    """是否启用 Rich 输出"""
    return get_config("ENABLE_RICH_OUTPUT", True)


def get_anomaly_risk_threshold() -> int:
    """获取异常风险阈值"""
    return get_config("ANOMALY_RISK_THRESHOLD", 50)
