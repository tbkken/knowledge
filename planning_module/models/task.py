"""
任务定义模型
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from .common import (
    TaskType, TaskStatus, DependencyType,
    ParamSource, BackoffStrategy, FailureHandling
)


class TaskTarget(BaseModel):
    """任务调用目标"""
    type: str = Field(..., description="目标类型: mcp_tool / a2a_agent")
    tool_id: Optional[str] = Field(None, description="MCP工具ID")
    agent_id: Optional[str] = Field(None, description="A2A Agent ID")
    name: str = Field(..., description="名称")
    mcp_config: Optional[Dict[str, Any]] = Field(None, description="MCP配置")
    endpoint: Optional[str] = Field(None, description="调用端点")
    method: Optional[str] = Field(None, description="调用方法")


class ParamBinding(BaseModel):
    """参数绑定"""
    source: ParamSource = Field(..., description="参数来源")
    slot_name: Optional[str] = Field(None, description="槽位名称（source=scenario_slot时）")
    task_id: Optional[str] = Field(None, description="来源任务ID（source=task_output时）")
    task_ids: Optional[List[str]] = Field(None, description="来源任务ID列表（source=tasks_output时）")
    output_field: Optional[str] = Field(None, description="输出字段名")
    aggregate_method: Optional[str] = Field(None, description="聚合方法（source=tasks_output时）")
    profile_field: Optional[str] = Field(None, description="用户画像字段（source=user_profile时）")
    context_field: Optional[str] = Field(None, description="上下文字段（source=context时）")
    default_value: Optional[Any] = Field(None, description="默认值")
    transform: Optional[str] = Field(None, description="转换函数名")
    required: bool = Field(True, description="是否必需")


class TaskDependency(BaseModel):
    """任务依赖"""
    task_id: str = Field(..., description="依赖的任务ID")
    dependency_type: DependencyType = Field(DependencyType.STRONG, description="依赖类型")
    wait_for_completion: bool = Field(True, description="是否等待完成")
    failure_handling: str = Field("skip_task", description="依赖失败时的处理: skip_task / use_default / continue")


class RetryPolicy(BaseModel):
    """重试策略"""
    max_attempts: int = Field(2, description="最大重试次数")
    backoff_strategy: BackoffStrategy = Field(BackoffStrategy.EXPONENTIAL, description="退避策略")
    backoff_base_ms: int = Field(100, description="退避基础时间(毫秒)")
    backoff_multiplier: float = Field(2.0, description="退避倍数")
    max_backoff_ms: int = Field(5000, description="最大退避时间(毫秒)")
    retry_on: List[str] = Field(
        default_factory=lambda: ["timeout", "5xx_error", "network_error"],
        description="触发重试的错误类型"
    )
    no_retry_on: List[str] = Field(
        default_factory=lambda: ["4xx_error", "auth_error", "validation_error"],
        description="不触发重试的错误类型"
    )


class FallbackStrategy(BaseModel):
    """降级策略"""
    enabled: bool = Field(True, description="是否启用降级")
    fallback_tool_id: Optional[str] = Field(None, description="降级工具ID")
    fallback_task_id: Optional[str] = Field(None, description="降级任务ID")
    fallback_on: List[str] = Field(
        default_factory=lambda: ["all_retries_failed", "api_unavailable"],
        description="触发降级的条件"
    )


class ErrorHandling(BaseModel):
    """错误处理"""
    on_failure: FailureHandling = Field(FailureHandling.CONTINUE, description="失败处理策略")
    collect_error_details: bool = Field(True, description="是否收集错误详情")


class ExecutionConfig(BaseModel):
    """执行配置"""
    timeout_ms: int = Field(3000, description="超时时间(毫秒)")
    retry_policy: RetryPolicy = Field(default_factory=RetryPolicy, description="重试策略")
    fallback_strategy: FallbackStrategy = Field(default_factory=FallbackStrategy, description="降级策略")
    error_handling: ErrorHandling = Field(default_factory=ErrorHandling, description="错误处理")


class ExpectedOutput(BaseModel):
    """期望输出"""
    type: str = Field("json", description="输出类型")
    schema: Optional[Dict[str, str]] = Field(None, description="输出Schema")


class Task(BaseModel):
    """任务定义"""
    task_id: str = Field(..., description="任务唯一标识")
    sequence: int = Field(..., description="任务序号")
    task_type: TaskType = Field(..., description="任务类型")
    scenario_id: str = Field(..., description="所属场景ID")
    scenario_name: str = Field(..., description="场景名称")
    description: Optional[str] = Field(None, description="任务描述")

    target: TaskTarget = Field(..., description="调用目标")

    input_params: Dict[str, Any] = Field(default_factory=dict, description="输入参数")
    param_binding: Dict[str, ParamBinding] = Field(default_factory=dict, description="参数绑定关系")

    expected_output: Optional[ExpectedOutput] = Field(None, description="期望输出")

    dependencies: List[TaskDependency] = Field(default_factory=list, description="任务依赖")

    execution_config: ExecutionConfig = Field(default_factory=ExecutionConfig, description="执行配置")

    priority: int = Field(10, description="优先级(1-10)")
    optional: bool = Field(False, description="是否可选任务")
    is_shared: bool = Field(False, description="是否公共任务")

    status: TaskStatus = Field(TaskStatus.PENDING, description="任务状态")
