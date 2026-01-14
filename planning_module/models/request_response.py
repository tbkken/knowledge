"""
API请求响应模型
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from .common import PlanningStatus, ErrorInfo, WarningInfo, TraceInfo
from .execution_plan import ExecutionPlan


class PlanningRequest(BaseModel):
    """规划请求"""
    request_id: str = Field(..., description="请求ID")
    session_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    perception_output: Dict[str, Any] = Field(..., description="感知模块输出")


class AdjustRequest(BaseModel):
    """调整请求"""
    plan_id: str = Field(..., description="计划ID")
    trigger: str = Field(..., description="触发原因")
    trigger_details: Dict[str, Any] = Field(default_factory=dict, description="触发详情")
    failed_task_id: Optional[str] = Field(None, description="失败的任务ID")


class PlanningResponse(BaseModel):
    """规划响应"""
    request_id: str = Field(..., description="请求ID")
    plan_id: str = Field(..., description="计划ID")
    session_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")

    status: PlanningStatus = Field(..., description="规划状态")

    execution_plan: Optional[ExecutionPlan] = Field(None, description="执行计划")

    trace: TraceInfo = Field(..., description="追踪信息")

    errors: List[ErrorInfo] = Field(default_factory=list, description="错误列表")
    warnings: List[WarningInfo] = Field(default_factory=list, description="警告列表")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
