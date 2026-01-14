"""
通用数据类型定义
"""
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field


class PerceptionStatus(str, Enum):
    """感知处理状态"""
    READY = "READY"  # 已准备好，可进入任务规划
    NEED_CLARIFICATION = "NEED_CLARIFICATION"  # 需要用户澄清
    ERROR = "ERROR"  # 处理失败


class SpeechAct(str, Enum):
    """用户输入的行为类型"""
    REQUEST = "request"  # 正常请求
    CORRECTION = "correction"  # 修正上一轮结果
    CONFIRMATION = "confirmation"  # 确认系统追问
    CANCELLATION = "cancellation"  # 取消当前请求
    CHIT_CHAT = "chit_chat"  # 闲聊


class SlotSource(str, Enum):
    """槽位来源"""
    USER_INPUT = "user_input"  # 用户当前输入
    CONTEXT_HISTORY = "context_history"  # 会话上下文
    USER_PROFILE = "user_profile"  # 用户画像
    CONTEXT_SHARED = "context_shared"  # 场景间共享


class EntityStatus(str, Enum):
    """实体状态"""
    RESOLVED = "RESOLVED"  # 已解析
    AMBIGUOUS = "AMBIGUOUS"  # 存在歧义
    MISSING = "MISSING"  # 缺失
    UNRESOLVED = "UNRESOLVED"  # 未解析
    FUZZY_MATCHED = "FUZZY_MATCHED"  # 模糊匹配
    INVALID_LOGIC = "INVALID_LOGIC"  # 逻辑不合理


class ErrorCode(str, Enum):
    """错误码"""
    # 1xxx: 输入相关错误
    INPUT_TOO_LONG = "1001"
    SENSITIVE_CONTENT_DETECTED = "1002"

    # 2xxx: 语义理解错误
    NO_INTENT_MATCHED = "2001"
    AMBIGUOUS_ENTITY = "2002"
    MISSING_REQUIRED_SLOT = "2003"
    INVALID_BUSINESS_LOGIC = "2004"

    # 3xxx: 系统错误
    LLM_CALL_TIMEOUT = "3001"
    KG_QUERY_FAILED = "3002"
    RATE_LIMIT_EXCEEDED = "3003"


class SlotSourceInfo(BaseModel):
    """槽位来源信息"""
    source: SlotSource = Field(..., description="槽位来源")
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度")
    original_text: Optional[str] = Field(None, description="原始文本")
    inherited_from_sequence: Optional[int] = Field(None, description="继承自哪个场景序号")


class ErrorInfo(BaseModel):
    """错误信息"""
    code: str = Field(..., description="错误码")
    type: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    user_message: Optional[str] = Field(None, description="用户友好的错误提示")


class WarningInfo(BaseModel):
    """警告信息"""
    code: str = Field(..., description="警告码")
    message: str = Field(..., description="警告消息")


class PipelineStage(BaseModel):
    """流水线阶段信息"""
    stage: str = Field(..., description="阶段名称")
    duration_ms: int = Field(..., description="耗时(毫秒)")
    success: bool = Field(True, description="是否成功")
    error: Optional[str] = Field(None, description="错误信息")


class TraceInfo(BaseModel):
    """追踪信息"""
    perception_latency_ms: int = Field(..., description="感知模块总耗时")
    llm_calls: int = Field(0, description="LLM调用次数")
    kg_queries: int = Field(0, description="知识图谱查询次数")
    pipeline_stages: list[PipelineStage] = Field(default_factory=list, description="流水线各阶段耗时")
