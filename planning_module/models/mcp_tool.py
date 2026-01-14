"""
MCP工具元数据模型
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from .common import MCPSourceType


class MCPParameter(BaseModel):
    """MCP工具参数定义"""
    name: str = Field(..., description="参数名称")
    type: str = Field(..., description="参数类型: string / integer / number / boolean / array / object")
    required: bool = Field(True, description="是否必需")
    description: str = Field("", description="参数描述")
    default: Optional[Any] = Field(None, description="默认值")
    enum: Optional[List[Any]] = Field(None, description="枚举值")
    items: Optional[Dict[str, Any]] = Field(None, description="数组元素类型定义")


class MCPConfig(BaseModel):
    """MCP配置"""
    server: str = Field(..., description="MCP服务器名称")
    method: str = Field("tools/call", description="调用方法")
    tool_name: str = Field(..., description="工具名称")


class MCPExample(BaseModel):
    """MCP调用示例"""
    request: Dict[str, Any] = Field(..., description="请求参数")
    response: Dict[str, Any] = Field(..., description="响应结果")


class MCPSLA(BaseModel):
    """MCP工具SLA"""
    avg_latency_ms: int = Field(200, description="平均延迟(毫秒)")
    p95_latency_ms: int = Field(500, description="P95延迟(毫秒)")
    availability: float = Field(0.999, description="可用性")


class MCPToolMetadata(BaseModel):
    """MCP工具元数据"""
    tool_id: str = Field(..., description="工具唯一标识")
    tool_name: str = Field(..., description="工具名称")
    tool_type: str = Field("mcp", description="工具类型")
    source_type: MCPSourceType = Field(..., description="来源类型")
    description: str = Field(..., description="工具描述")
    version: str = Field("1.0.0", description="版本号")
    category: str = Field(..., description="分类")
    tags: List[str] = Field(default_factory=list, description="标签")

    mcp_config: MCPConfig = Field(..., description="MCP配置")

    parameters: List[MCPParameter] = Field(default_factory=list, description="参数列表")

    response_schema: Optional[Dict[str, Any]] = Field(None, description="响应Schema")

    examples: List[MCPExample] = Field(default_factory=list, description="调用示例")

    sla: MCPSLA = Field(default_factory=MCPSLA, description="SLA指标")

    # 向量嵌入（用于语义检索）
    embedding: Optional[List[float]] = Field(None, description="向量嵌入")

    # 历史成功率（用于排序）
    success_rate: float = Field(1.0, description="历史成功率")

    enabled: bool = Field(True, description="是否启用")


class MCPRecallResult(BaseModel):
    """MCP工具召回结果"""
    tool: MCPToolMetadata = Field(..., description="MCP工具元数据")
    score: float = Field(..., description="综合得分")
    semantic_score: float = Field(0.0, description="语义匹配得分")
    tag_score: float = Field(0.0, description="标签匹配得分")
    category_score: float = Field(0.0, description="分类匹配得分")
    success_rate_score: float = Field(0.0, description="历史成功率得分")
    sla_score: float = Field(0.0, description="SLA得分")
