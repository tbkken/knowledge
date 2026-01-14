"""
Blackboard（全局看板）数据模型 - 会话级上下文状态存储
"""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field
from .common import SpeechAct


class EntityInfo(BaseModel):
    """上下文实体信息"""
    value: Any = Field(..., description="实体值")
    confidence: float = Field(..., ge=0.0, le=1.0, description="置信度")
    source: str = Field(..., description="来源: user_input / context / profile")
    mentioned_at: datetime = Field(..., description="提及时间")
    turn_number: int = Field(..., description="对话轮次")


class ContextInfo(BaseModel):
    """上下文信息"""
    entities: dict[str, EntityInfo] = Field(default_factory=dict, description="上下文实体字典")
    active_scenarios: list[str] = Field(default_factory=list, description="当前活跃的场景列表")
    pending_clarification: Optional[dict] = Field(None, description="待澄清的内容")


class HistoryTurn(BaseModel):
    """历史对话轮次"""
    turn: int = Field(..., description="轮次编号")
    user_input: str = Field(..., description="用户输入")
    speech_act: SpeechAct = Field(..., description="行为类型")
    recognized_intents: list[str] = Field(default_factory=list, description="识别到的意图列表")
    timestamp: datetime = Field(..., description="时间戳")


class Blackboard(BaseModel):
    """Blackboard（全局看板）- 会话级上下文状态"""
    session_id: str = Field(..., description="会话唯一标识")
    user_id: str = Field(..., description="用户ID")
    created_at: datetime = Field(default_factory=datetime.now, description="会话创建时间")
    last_updated: datetime = Field(default_factory=datetime.now, description="最后更新时间")
    ttl: int = Field(1800, description="过期时间（秒），默认1800秒（30分钟）")
    status: str = Field("active", description="会话状态: active / waiting_clarification / expired")

    context: ContextInfo = Field(default_factory=ContextInfo, description="上下文信息")
    history: list[HistoryTurn] = Field(default_factory=list, description="历史对话记录")

    clarification_count: int = Field(0, description="澄清次数")
    slot_clarification_count: dict[str, int] = Field(default_factory=dict, description="单槽位澄清次数统计")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    def add_entity(
        self,
        key: str,
        value: Any,
        confidence: float,
        source: str,
        turn_number: int
    ):
        """添加或更新实体"""
        self.context.entities[key] = EntityInfo(
            value=value,
            confidence=confidence,
            source=source,
            mentioned_at=datetime.now(),
            turn_number=turn_number
        )
        self.last_updated = datetime.now()

    def get_entity(self, key: str) -> Optional[EntityInfo]:
        """获取实体"""
        return self.context.entities.get(key)

    def add_history(
        self,
        user_input: str,
        speech_act: SpeechAct,
        recognized_intents: list[str]
    ):
        """添加历史记录"""
        turn = len(self.history) + 1
        self.history.append(HistoryTurn(
            turn=turn,
            user_input=user_input,
            speech_act=speech_act,
            recognized_intents=recognized_intents,
            timestamp=datetime.now()
        ))
        self.last_updated = datetime.now()

    def increment_clarification(self, slot_name: Optional[str] = None):
        """增加澄清次数"""
        self.clarification_count += 1
        if slot_name:
            self.slot_clarification_count[slot_name] = \
                self.slot_clarification_count.get(slot_name, 0) + 1
        self.last_updated = datetime.now()

    def should_stop_clarification(self, slot_name: Optional[str] = None) -> bool:
        """判断是否应该停止澄清"""
        # 单槽位澄清次数上限：2次
        if slot_name and self.slot_clarification_count.get(slot_name, 0) >= 2:
            return True
        # 单会话澄清总次数上限：3次
        if self.clarification_count >= 3:
            return True
        return False
