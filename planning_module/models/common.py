"""
通用数据类型定义
"""
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class PlanningStatus(str, Enum):
    """规划状态"""
    READY = "ready"                    # 计划已生成，可执行
    EXECUTING = "executing"            # 执行中
    ADJUSTING = "adjusting"            # 调整中
    COMPLETED = "completed"            # 已完成
    FAILED = "failed"                  # 规划失败


class TaskType(str, Enum):
    """任务类型"""
    MCP_TOOL_CALL = "mcp_tool_call"    # MCP工具调用
    A2A_AGENT_CALL = "a2a_agent_call"  # A2A Agent调用
    KNOWLEDGE_QUERY = "knowledge_query" # 知识检索


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class DependencyType(str, Enum):
    """依赖类型"""
    STRONG = "strong"      # 强依赖：必须等待
    WEAK = "weak"          # 弱依赖：优先等待，失败可继续
    OPTIONAL = "optional"  # 可选依赖


class ParamSource(str, Enum):
    """参数来源"""
    SCENARIO_SLOT = "scenario_slot"      # 来自场景槽位
    TASK_OUTPUT = "task_output"          # 来自其他任务输出
    TASKS_OUTPUT = "tasks_output"        # 来自多个任务输出聚合
    USER_PROFILE = "user_profile"        # 来自用户画像
    CONTEXT = "context"                  # 来自会话上下文
    DEFAULT_VALUE = "default_value"      # 使用默认值


class BackoffStrategy(str, Enum):
    """退避策略"""
    FIXED = "fixed"
    EXPONENTIAL = "exponential"
    LINEAR = "linear"


class FailureHandling(str, Enum):
    """失败处理策略"""
    CONTINUE = "continue"              # 继续执行后续任务
    SKIP_SCENARIO = "skip_scenario"    # 跳过当前场景
    STOP_ALL = "stop_all"              # 停止所有执行


class MCPSourceType(str, Enum):
    """MCP工具来源类型"""
    OPENAPI = "openapi"          # OpenAPI封装
    CUSTOM = "custom"            # 自定义工具
    SYSTEM = "system"            # 系统工具
    THIRD_PARTY = "third_party"  # 第三方MCP工具


class PlanningErrorCode(str, Enum):
    """规划模块错误码"""
    # 40xx: 输入验证错误
    INVALID_INPUT_STATUS = "4001"
    EMPTY_EXECUTION_PLAN = "4002"
    MISSING_REQUIRED_SLOT = "4003"
    INVALID_SLOT_TYPE = "4004"
    INVALID_SESSION = "4005"
    # 41xx: 全局规划错误
    CIRCULAR_DEPENDENCY = "4101"
    # 42xx: MCP工具召回错误
    MCP_TOOL_RECALL_FAILED = "4201"
    NO_MCP_TOOL_MATCHED = "4202"
    PARAM_MAPPING_FAILED = "4203"
    # 43xx: A2A Agent错误
    A2A_AGENT_RECALL_FAILED = "4301"
    # 44xx: 知识检索错误
    KNOWLEDGE_SEARCH_FAILED = "4401"
    # 50xx: 系统错误
    PLANNING_TIMEOUT = "5001"
    INTERNAL_ERROR = "5002"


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
    planning_latency_ms: int = Field(..., description="规划模块总耗时")
    mcp_recall_count: int = Field(0, description="MCP工具召回次数")
    agent_recall_count: int = Field(0, description="Agent召回次数")
    knowledge_query_count: int = Field(0, description="知识检索次数")
    llm_calls: int = Field(0, description="LLM调用次数")
    pipeline_stages: List[PipelineStage] = Field(default_factory=list, description="流水线各阶段耗时")
