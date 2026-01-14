"""
数据模型模块
"""
from .common import (
    PerceptionStatus,
    SpeechAct,
    SlotSource,
    EntityStatus,
    ErrorCode,
    SlotSourceInfo,
    ErrorInfo,
    WarningInfo,
    PipelineStage,
    TraceInfo
)
from .blackboard import Blackboard, EntityInfo, ContextInfo, HistoryTurn
from .user_profile import UserProfile, UserPreferences, Demographics, PriceRange
from .scenario import (
    ScenarioSchema,
    SlotDefinition,
    SlotValidation,
    BusinessRule,
    ScenarioDependencies,
    ScenarioMetadata
)
from .perception import (
    PerceptionRequest,
    PerceptionResponse,
    ExecutionScenario,
    ClarificationContext,
    ClarificationOption,
    ContextSnapshot,
    InputInfo,
    InputContent,
    RequestContext,
    DeviceInfo
)

__all__ = [
    # common
    "PerceptionStatus",
    "SpeechAct",
    "SlotSource",
    "EntityStatus",
    "ErrorCode",
    "SlotSourceInfo",
    "ErrorInfo",
    "WarningInfo",
    "PipelineStage",
    "TraceInfo",
    # blackboard
    "Blackboard",
    "EntityInfo",
    "ContextInfo",
    "HistoryTurn",
    # user_profile
    "UserProfile",
    "UserPreferences",
    "Demographics",
    "PriceRange",
    # scenario
    "ScenarioSchema",
    "SlotDefinition",
    "SlotValidation",
    "BusinessRule",
    "ScenarioDependencies",
    "ScenarioMetadata",
    # perception
    "PerceptionRequest",
    "PerceptionResponse",
    "ExecutionScenario",
    "ClarificationContext",
    "ClarificationOption",
    "ContextSnapshot",
    "InputInfo",
    "InputContent",
    "RequestContext",
    "DeviceInfo",
]
