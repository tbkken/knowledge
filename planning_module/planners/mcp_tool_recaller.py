"""
MCP工具召回服务 - REQ-TP-03
"""
import logging
from typing import List, Dict, Any, Optional, Tuple

from ..models import (
    ScenarioContext,
    MCPToolMetadata,
    MCPRecallResult,
    Task,
    TaskType,
    TaskTarget,
    ParamBinding,
    ParamSource,
    TaskDependency,
    DependencyType,
    ExecutionConfig,
    FallbackStrategy,
    ExpectedOutput
)
from ..services import MilvusClient, PlanningMySQLClient, EmbeddingClient

logger = logging.getLogger(__name__)


class MCPToolRecaller:
    """MCP工具召回服务"""

    # 召回权重配置
    SEMANTIC_WEIGHT = 0.5
    TAG_WEIGHT = 0.2
    CATEGORY_WEIGHT = 0.1
    SUCCESS_RATE_WEIGHT = 0.1
    SLA_WEIGHT = 0.1

    def __init__(
        self,
        milvus_client: MilvusClient,
        mysql_client: PlanningMySQLClient,
        embedding_client: EmbeddingClient,
        top_k: int = 3
    ):
        """
        初始化MCP工具召回服务

        Args:
            milvus_client: Milvus向量检索客户端
            mysql_client: MySQL元数据客户端
            embedding_client: Embedding服务客户端
            top_k: 召回数量
        """
        self.milvus_client = milvus_client
        self.mysql_client = mysql_client
        self.embedding_client = embedding_client
        self.top_k = top_k

    def recall(
        self,
        scenario: ScenarioContext,
        top_k: Optional[int] = None
    ) -> List[MCPRecallResult]:
        """
        召回MCP工具 - REQ-TP-03-02

        Args:
            scenario: 场景上下文
            top_k: 召回数量

        Returns:
            召回结果列表
        """
        if top_k is None:
            top_k = self.top_k

        logger.info(f"[MCPToolRecaller] Recalling tools for scenario: {scenario.scenario_id}")

        # 1. 生成查询向量
        query_embedding = self._generate_query_embedding(scenario)

        if query_embedding:
            # 2. 向量检索
            candidates = self._vector_search(query_embedding, top_k * 10)
        else:
            # 降级：使用分类和标签检索
            logger.warning("[MCPToolRecaller] Embedding failed, falling back to category search")
            candidates = self._fallback_search(scenario)

        if not candidates:
            logger.warning(f"[MCPToolRecaller] No candidates found for scenario: {scenario.scenario_id}")
            return []

        # 3. 精排
        results = self._rerank(scenario, candidates)

        # 4. 返回Top-K
        top_results = results[:top_k]
        logger.info(f"[MCPToolRecaller] Recalled {len(top_results)} tools for scenario: {scenario.scenario_id}")

        return top_results

    def _generate_query_embedding(
        self,
        scenario: ScenarioContext
    ) -> Optional[List[float]]:
        """生成查询向量 - REQ-TP-03-02"""
        # 构建查询文本
        query_text = f"{scenario.scenario_name} {scenario.scenario_id}"

        # 添加槽位名称
        if scenario.slots:
            slot_names = list(scenario.slots.keys())
            query_text += f" 参数: {', '.join(slot_names)}"

        logger.debug(f"[MCPToolRecaller] Query text: {query_text}")

        # 获取向量
        embedding = self.embedding_client.embed_text(query_text)
        return embedding

    def _vector_search(
        self,
        embedding: List[float],
        top_k: int
    ) -> List[MCPToolMetadata]:
        """向量检索 - REQ-TP-03-02"""
        # 从Milvus检索
        search_results = self.milvus_client.search_mcp_tools(
            query_embedding=embedding,
            top_k=top_k
        )

        if not search_results:
            return []

        # 获取工具详细信息
        tool_ids = [r.get("tool_id") for r in search_results if r.get("tool_id")]
        tools = self.mysql_client.get_mcp_tools_by_ids(tool_ids)

        # 保持顺序
        tool_map = {t.tool_id: t for t in tools}
        ordered_tools = [tool_map[tid] for tid in tool_ids if tid in tool_map]

        return ordered_tools

    def _fallback_search(
        self,
        scenario: ScenarioContext
    ) -> List[MCPToolMetadata]:
        """降级搜索"""
        # 根据场景ID推断分类
        category_mapping = {
            "product_spec_query": "product",
            "phone_price_comparison": "price",
            "promotion_query": "promotion",
            "stock_query": "inventory",
            "price_query": "price",
        }

        category = category_mapping.get(scenario.scenario_id, "product")
        tools = self.mysql_client.search_mcp_tools_by_category(category)

        if not tools:
            # 获取所有工具
            tools = self.mysql_client.get_all_mcp_tools(limit=100)

        return tools

    def _rerank(
        self,
        scenario: ScenarioContext,
        candidates: List[MCPToolMetadata]
    ) -> List[MCPRecallResult]:
        """精排 - REQ-TP-03-02"""
        results = []

        for tool in candidates:
            # 计算各项得分
            semantic_score = self._calculate_semantic_score(scenario, tool)
            tag_score = self._calculate_tag_score(scenario, tool)
            category_score = self._calculate_category_score(scenario, tool)
            success_rate_score = tool.success_rate
            sla_score = self._calculate_sla_score(tool)

            # 加权融合
            total_score = (
                self.SEMANTIC_WEIGHT * semantic_score +
                self.TAG_WEIGHT * tag_score +
                self.CATEGORY_WEIGHT * category_score +
                self.SUCCESS_RATE_WEIGHT * success_rate_score +
                self.SLA_WEIGHT * sla_score
            )

            results.append(MCPRecallResult(
                tool=tool,
                score=total_score,
                semantic_score=semantic_score,
                tag_score=tag_score,
                category_score=category_score,
                success_rate_score=success_rate_score,
                sla_score=sla_score
            ))

        # 按得分排序
        results.sort(key=lambda x: x.score, reverse=True)
        return results

    def _calculate_semantic_score(
        self,
        scenario: ScenarioContext,
        tool: MCPToolMetadata
    ) -> float:
        """计算语义匹配得分"""
        # 简单的关键词匹配
        scenario_keywords = set(scenario.scenario_name.lower().split())
        scenario_keywords.add(scenario.scenario_id.lower())

        tool_keywords = set(tool.tool_name.lower().split())
        tool_keywords.add(tool.tool_id.lower())
        tool_keywords.update(word.lower() for word in tool.description.split())

        # 计算交集比例
        intersection = scenario_keywords & tool_keywords
        if not scenario_keywords:
            return 0.5

        return len(intersection) / len(scenario_keywords)

    def _calculate_tag_score(
        self,
        scenario: ScenarioContext,
        tool: MCPToolMetadata
    ) -> float:
        """计算标签匹配得分"""
        # 从场景ID提取可能的标签
        scenario_tags = set()
        for part in scenario.scenario_id.split("_"):
            scenario_tags.add(part.lower())

        tool_tags = set(tag.lower() for tag in tool.tags)

        if not tool_tags:
            return 0.0

        intersection = scenario_tags & tool_tags
        return len(intersection) / max(len(scenario_tags), 1)

    def _calculate_category_score(
        self,
        scenario: ScenarioContext,
        tool: MCPToolMetadata
    ) -> float:
        """计算分类匹配得分"""
        # 简单的分类匹配
        scenario_id = scenario.scenario_id.lower()
        tool_category = tool.category.lower()

        if tool_category in scenario_id or scenario_id in tool_category:
            return 1.0

        # 部分匹配
        for part in scenario_id.split("_"):
            if part in tool_category:
                return 0.5

        return 0.0

    def _calculate_sla_score(self, tool: MCPToolMetadata) -> float:
        """计算SLA得分"""
        # 基于延迟和可用性计算
        latency_score = max(0, 1 - tool.sla.p95_latency_ms / 1000)  # 1秒以内满分
        availability_score = tool.sla.availability

        return (latency_score + availability_score) / 2

    def map_parameters(
        self,
        scenario: ScenarioContext,
        tool: MCPToolMetadata
    ) -> Dict[str, ParamBinding]:
        """参数映射 - REQ-TP-03-03"""
        bindings = {}

        for param in tool.parameters:
            param_name = param.name
            binding = None

            # 1. 名称匹配
            if param_name in scenario.slots:
                binding = ParamBinding(
                    source=ParamSource.SCENARIO_SLOT,
                    slot_name=param_name,
                    required=param.required
                )

            # 2. 常见映射
            elif param_name == "product_id" and "product_model" in scenario.slots:
                binding = ParamBinding(
                    source=ParamSource.SCENARIO_SLOT,
                    slot_name="product_model",
                    transform="entity_to_product_id",
                    required=param.required
                )

            # 3. 默认值
            elif param.default is not None:
                binding = ParamBinding(
                    source=ParamSource.DEFAULT_VALUE,
                    default_value=param.default,
                    required=False
                )

            # 4. 从公共任务输出获取
            elif param_name in ["product_id", "product_name"]:
                binding = ParamBinding(
                    source=ParamSource.TASK_OUTPUT,
                    task_id="task_000",
                    output_field=param_name,
                    required=param.required
                )

            if binding:
                bindings[param_name] = binding

        return bindings

    def validate_parameters(
        self,
        tool: MCPToolMetadata,
        param_bindings: Dict[str, ParamBinding],
        slots: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """参数校验 - REQ-TP-03-03"""
        missing_params = []

        for param in tool.parameters:
            if param.required:
                if param.name not in param_bindings:
                    missing_params.append(param.name)
                    continue

                binding = param_bindings[param.name]
                if binding.source == ParamSource.SCENARIO_SLOT:
                    if binding.slot_name not in slots:
                        missing_params.append(param.name)

        is_valid = len(missing_params) == 0
        return is_valid, missing_params

    def create_task(
        self,
        scenario: ScenarioContext,
        tool: MCPToolMetadata,
        param_bindings: Dict[str, ParamBinding],
        sequence: int,
        fallback_tool: Optional[MCPToolMetadata] = None,
        shared_task_id: Optional[str] = None
    ) -> Task:
        """创建任务 - REQ-TP-03-04"""
        task_id = f"task_{sequence:03d}"

        # 构建输入参数
        input_params = {}
        for param_name, binding in param_bindings.items():
            if binding.source == ParamSource.SCENARIO_SLOT and binding.slot_name:
                input_params[param_name] = scenario.slots.get(binding.slot_name)
            elif binding.source == ParamSource.DEFAULT_VALUE:
                input_params[param_name] = binding.default_value
            else:
                input_params[param_name] = None  # 将在运行时绑定

        # 构建依赖
        dependencies = []
        if shared_task_id:
            dependencies.append(TaskDependency(
                task_id=shared_task_id,
                dependency_type=DependencyType.STRONG,
                wait_for_completion=True,
                failure_handling="skip_task"
            ))

        # 检查参数绑定中是否有来自其他任务的
        for binding in param_bindings.values():
            if binding.source == ParamSource.TASK_OUTPUT and binding.task_id:
                if binding.task_id not in [d.task_id for d in dependencies]:
                    dependencies.append(TaskDependency(
                        task_id=binding.task_id,
                        dependency_type=DependencyType.STRONG,
                        wait_for_completion=True,
                        failure_handling="skip_task"
                    ))

        # 构建降级策略
        fallback_strategy = FallbackStrategy(
            enabled=fallback_tool is not None,
            fallback_tool_id=fallback_tool.tool_id if fallback_tool else None
        )

        # 构建执行配置
        execution_config = ExecutionConfig(
            timeout_ms=tool.sla.p95_latency_ms * 2,  # 超时设为P95的2倍
            fallback_strategy=fallback_strategy
        )

        return Task(
            task_id=task_id,
            sequence=sequence,
            task_type=TaskType.MCP_TOOL_CALL,
            scenario_id=scenario.scenario_id,
            scenario_name=scenario.scenario_name,
            description=f"调用{tool.tool_name}",
            target=TaskTarget(
                type="mcp_tool",
                tool_id=tool.tool_id,
                name=tool.tool_name,
                mcp_config=tool.mcp_config.model_dump() if tool.mcp_config else None
            ),
            input_params=input_params,
            param_binding=param_bindings,
            expected_output=ExpectedOutput(
                type="json",
                schema=tool.response_schema
            ) if tool.response_schema else None,
            dependencies=dependencies,
            execution_config=execution_config,
            priority=scenario.priority,
            optional=False,
            is_shared=False
        )
