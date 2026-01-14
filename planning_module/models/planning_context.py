"""
规划上下文模型
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class ScenarioContext(BaseModel):
    """场景上下文"""
    scenario_id: str = Field(..., description="场景ID")
    scenario_name: str = Field(..., description="场景名称")
    sequence: int = Field(..., description="执行序号")
    priority: int = Field(10, description="优先级")
    slots: Dict[str, Any] = Field(default_factory=dict, description="槽位值字典")
    slot_sources: Dict[str, Any] = Field(default_factory=dict, description="槽位来源信息")
    dependencies: Optional[List[int]] = Field(None, description="依赖的场景序号列表")


class BlackboardSnapshot(BaseModel):
    """Blackboard快照"""
    entities: Dict[str, Any] = Field(default_factory=dict, description="实体信息")
    active_scenarios: List[str] = Field(default_factory=list, description="活跃场景列表")
    history: List[Dict[str, Any]] = Field(default_factory=list, description="对话历史")


class UserProfileSnapshot(BaseModel):
    """用户画像快照"""
    user_id: str = Field(..., description="用户ID")
    preferences: Dict[str, Any] = Field(default_factory=dict, description="用户偏好")
    demographics: Dict[str, Any] = Field(default_factory=dict, description="人口统计")
    vip_level: int = Field(0, description="VIP等级")


class PlanningContext(BaseModel):
    """规划上下文"""
    request_id: str = Field(..., description="请求ID")
    session_id: str = Field(..., description="会话ID")
    user_id: str = Field(..., description="用户ID")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")

    # 来自感知模块的输出
    perception_status: str = Field(..., description="感知模块状态")
    scenarios: List[ScenarioContext] = Field(default_factory=list, description="场景列表")

    # 上下文信息
    blackboard: BlackboardSnapshot = Field(default_factory=BlackboardSnapshot, description="Blackboard快照")
    user_profile: Optional[UserProfileSnapshot] = Field(None, description="用户画像")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
