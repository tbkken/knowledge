"""
执行计划模型
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from .common import PlanningStatus
from .task import Task


class GlobalConfig(BaseModel):
    """全局执行配置"""
    execution_mode: str = Field("sequential", description="执行模式: sequential / parallel")
    timeout_ms: int = Field(30000, description="全局超时时间(毫秒)")
    stop_on_first_error: bool = Field(False, description="遇到第一个错误是否停止")


class AdjustmentChange(BaseModel):
    """调整变更记录"""
    type: str = Field(..., description="变更类型: task_added / task_updated / task_removed")
    task_id: str = Field(..., description="任务ID")
    field: Optional[str] = Field(None, description="变更字段")
    old_value: Optional[Any] = Field(None, description="旧值")
    new_value: Optional[Any] = Field(None, description="新值")


class AdjustmentRecord(BaseModel):
    """调整记录"""
    version: int = Field(..., description="版本号")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
    trigger: str = Field(..., description="触发原因: task_failed / task_timeout / user_intervention / new_info")
    trigger_details: Dict[str, Any] = Field(default_factory=dict, description="触发详情")
    adjustment: str = Field(..., description="调整策略: retry / switch_fallback / add_task / skip_task / adjust_param / stop")
    changes: List[AdjustmentChange] = Field(default_factory=list, description="变更列表")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class PlanningMetadata(BaseModel):
    """规划元数据"""
    planning_latency_ms: int = Field(0, description="规划耗时(毫秒)")
    mcp_recall_count: int = Field(0, description="MCP工具召回次数")
    agent_recall_count: int = Field(0, description="Agent召回次数")
    knowledge_query_count: int = Field(0, description="知识检索次数")
    total_tasks: int = Field(0, description="任务总数")
    shared_tasks: int = Field(0, description="公共任务数量")
    scenarios_count: int = Field(0, description="场景数量")


class ExecutionPlan(BaseModel):
    """执行计划"""
    plan_id: str = Field(..., description="计划唯一标识")
    request_id: str = Field(..., description="请求ID")
    session_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    version: int = Field(1, description="计划版本号")
    status: PlanningStatus = Field(PlanningStatus.READY, description="计划状态")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")

    tasks: List[Task] = Field(default_factory=list, description="任务序列")

    global_config: GlobalConfig = Field(default_factory=GlobalConfig, description="全局执行配置")

    adjustment_history: List[AdjustmentRecord] = Field(default_factory=list, description="调整历史")

    metadata: PlanningMetadata = Field(default_factory=PlanningMetadata, description="规划元数据")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
