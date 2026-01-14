"""
A2A Agent元数据模型
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class A2AConfig(BaseModel):
    """A2A配置"""
    endpoint: str = Field(..., description="Agent端点")
    protocol_version: str = Field("1.0", description="A2A协议版本")
    auth_type: str = Field("jwt", description="认证类型")
    supported_operations: List[str] = Field(
        default_factory=lambda: ["invoke", "query_status", "cancel"],
        description="支持的操作"
    )


class A2AExecutionConfig(BaseModel):
    """Agent执行配置"""
    timeout_ms: int = Field(10000, description="超时时间(毫秒)")
    max_retries: int = Field(1, description="最大重试次数")
    async_mode: bool = Field(True, description="是否异步调用")


class A2ASLA(BaseModel):
    """Agent SLA"""
    avg_latency_ms: int = Field(2000, description="平均延迟(毫秒)")
    p95_latency_ms: int = Field(5000, description="P95延迟(毫秒)")
    availability: float = Field(0.99, description="可用性")


class A2AAgentMetadata(BaseModel):
    """A2A Agent元数据"""
    agent_id: str = Field(..., description="Agent唯一标识")
    agent_name: str = Field(..., description="Agent名称")
    agent_type: str = Field(..., description="Agent类型: conversational / task / hybrid")
    protocol: str = Field("a2a", description="通信协议")
    description: str = Field(..., description="Agent描述")
    version: str = Field("1.0.0", description="版本号")
    category: str = Field(..., description="分类")
    tags: List[str] = Field(default_factory=list, description="标签")

    capabilities: List[str] = Field(default_factory=list, description="能力列表")

    a2a_config: A2AConfig = Field(..., description="A2A配置")

    input_schema: Optional[Dict[str, Any]] = Field(None, description="输入Schema")
    output_schema: Optional[Dict[str, Any]] = Field(None, description="输出Schema")

    execution_config: A2AExecutionConfig = Field(
        default_factory=A2AExecutionConfig,
        description="执行配置"
    )

    sla: A2ASLA = Field(default_factory=A2ASLA, description="SLA指标")

    # 向量嵌入
    embedding: Optional[List[float]] = Field(None, description="向量嵌入")

    # 负载信息
    current_load: float = Field(0.0, description="当前负载(0-1)")

    # 历史成功率
    success_rate: float = Field(1.0, description="历史成功率")

    enabled: bool = Field(True, description="是否启用")


class A2ARecallResult(BaseModel):
    """A2A Agent召回结果"""
    agent: A2AAgentMetadata = Field(..., description="Agent元数据")
    score: float = Field(..., description="综合得分")
    capability_score: float = Field(0.0, description="能力匹配得分")
    load_score: float = Field(0.0, description="负载得分")
    success_rate_score: float = Field(0.0, description="历史成功率得分")
