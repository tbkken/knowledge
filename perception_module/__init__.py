"""
感知输入模块 - AI中台能力

将用户的自然语言输入转换为明确、无歧义、结构化的场景执行请求
"""

__version__ = "1.0.0"
__author__ = "AI Platform Team"

# 自动初始化日志配置（必须在最前面）
from . import logging_config

from .core import Config, PerceptionPipeline
from .models import (
    PerceptionRequest,
    PerceptionResponse,
    PerceptionStatus,
    SpeechAct,
    ExecutionScenario,
    InputInfo,
    InputContent
)

__all__ = [
    "Config",
    "PerceptionPipeline",
    "PerceptionRequest",
    "PerceptionResponse",
    "PerceptionStatus",
    "SpeechAct",
    "ExecutionScenario",
    "InputInfo",
    "InputContent",
]
