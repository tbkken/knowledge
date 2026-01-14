"""数据模型定义

使用 Pydantic 定义 Skill、执行计划等数据结构
"""
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class SkillMetadata(BaseModel):
    """Skill 元数据"""
    name: str = Field(..., description="Skill 名称")
    version: str = Field(..., description="版本号")
    author: str = Field(..., description="作者")
    description: str = Field(..., description="描述")


class SkillConfig(BaseModel):
    """Skill 配置"""
    metadata: SkillMetadata = Field(..., description="元数据")
    tools: List[str] = Field(..., description="可用的 MCP 工具列表")
    orchestration_guidelines: str = Field(..., description="编排指导原则")


class ExecutionStep(BaseModel):
    """执行步骤"""
    name: str = Field(..., description="步骤名称")
    tool: str = Field(..., description="MCP 工具名称")
    params: Dict[str, Any] = Field(..., description="工具参数")
    output: Optional[str] = Field(None, description="保存到上下文的变量名")
    on_error: Literal["stop", "continue", "retry"] = Field(
        "stop",
        description="错误处理策略"
    )
    retry_count: Optional[int] = Field(None, description="重试次数")
    retry_delay: Optional[int] = Field(None, description="重试延迟（秒）")
    reasoning: Optional[str] = Field(None, description="为什么需要这一步")

    @field_validator('retry_count', 'retry_delay')
    @classmethod
    def validate_retry_fields(cls, v, info):
        """验证重试相关字段"""
        # 只在 on_error='retry' 时才需要这些字段
        return v


class ExecutionPlan(BaseModel):
    """执行计划"""
    steps: List[ExecutionStep] = Field(..., description="执行步骤列表")

    @field_validator('steps')
    @classmethod
    def validate_steps_not_empty(cls, v):
        """验证步骤列表不为空"""
        if not v:
            raise ValueError("执行计划至少需要一个步骤")
        return v
