"""
感知输出协议 - 传递给任务规划模块的标准输出
"""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field
from .common import PerceptionStatus, SlotSourceInfo, ErrorInfo, WarningInfo, TraceInfo


class ExecutionScenario(BaseModel):
    """执行场景"""
    sequence: int = Field(..., description="执行序号")
    scenario_id: str = Field(..., description="场景ID")
    scenario_name: str = Field(..., description="场景名称")
    priority: int = Field(10, description="优先级")
    slots: dict[str, Any] = Field(default_factory=dict, description="槽位值字典")
    slot_sources: dict[str, SlotSourceInfo] = Field(default_factory=dict, description="槽位来源信息")
    dependencies: Optional[list[int]] = Field(None, description="依赖的场景序号列表")


class ClarificationOption(BaseModel):
    """澄清选项"""
    id: str = Field(..., description="选项ID")
    label: str = Field(..., description="选项显示文本")
    value: Optional[Any] = Field(None, description="选项值")


class ClarificationContext(BaseModel):
    """澄清上下文"""
    clarification_type: str = Field(..., description="澄清类型: MISSING_SLOT / AMBIGUOUS / INVALID_LOGIC")
    slot_name: Optional[str] = Field(None, description="需要澄清的槽位名称")
    scenario_id: Optional[str] = Field(None, description="相关场景ID")
    message: str = Field(..., description="澄清消息")
    options: Optional[list[ClarificationOption]] = Field(None, description="候选选项列表")
    allow_free_text: bool = Field(True, description="是否允许自由文本输入")


class ContextSnapshot(BaseModel):
    """上下文快照"""
    blackboard: dict = Field(..., description="Blackboard状态快照")
    turn_number: int = Field(..., description="当前对话轮次")
    last_speech_act: str = Field(..., description="上一轮的Speech Act")


class InputContent(BaseModel):
    """输入内容"""
    text: str = Field(..., description="文本内容")


class InputInfo(BaseModel):
    """输入信息"""
    modality: str = Field("text", description="输入模态")
    content: InputContent = Field(..., description="输入内容")


class DeviceInfo(BaseModel):
    """设备信息"""
    platform: Optional[str] = Field(None, description="平台")
    version: Optional[str] = Field(None, description="版本")


class RequestContext(BaseModel):
    """请求上下文"""
    source: Optional[str] = Field(None, description="来源")
    device_info: Optional[DeviceInfo] = Field(None, description="设备信息")


class PerceptionRequest(BaseModel):
    """感知输入请求"""
    request_id: str = Field(..., description="请求ID")
    session_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    input: InputInfo = Field(..., description="输入信息")
    context: Optional[RequestContext] = Field(None, description="请求上下文")


class PerceptionResponse(BaseModel):
    """感知输出响应"""
    request_id: str = Field(..., description="请求ID")
    session_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")

    status: PerceptionStatus = Field(..., description="处理状态")
    clarification_msg: Optional[str] = Field(None, description="澄清消息")
    clarification_context: Optional[ClarificationContext] = Field(None, description="澄清上下文")

    execution_plan: list[ExecutionScenario] = Field(default_factory=list, description="执行计划")

    context_snapshot: Optional[ContextSnapshot] = Field(None, description="上下文快照")

    trace: TraceInfo = Field(..., description="追踪信息")

    errors: list[ErrorInfo] = Field(default_factory=list, description="错误列表")
    warnings: list[WarningInfo] = Field(default_factory=list, description="警告列表")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
