"""
A2A Agent召回服务 - REQ-TP-04
"""
import logging
from typing import List, Optional

from ..models import (
    ScenarioContext,
    A2AAgentMetadata,
    A2ARecallResult,
    Task,
    TaskType,
    TaskTarget,
    ParamBinding,
    ParamSource,
    ExecutionConfig,
    FallbackStrategy
)
from ..services import MilvusClient, PlanningMySQLClient, EmbeddingClient

logger = logging.getLogger(__name__)


class A2AAgentRecaller:
    """A2A Agent召回服务"""

    CAPABILITY_WEIGHT = 0.4
    LOAD_WEIGHT = 0.2
    SUCCESS_RATE_WEIGHT = 0.3
    SLA_WEIGHT = 0.1

    def __init__(
        self,
        milvus_client: MilvusClient,
        mysql_client: PlanningMySQLClient,
        embedding_client: EmbeddingClient,
        load_threshold: float = 0.8
    ):
        """
        初始化A2A Agent召回服务

        Args:
            milvus_client: Milvus向量检索客户端
            mysql_client: MySQL元数据客户端
            embedding_client: Embedding服务客户端
            load_threshold: 负载阈值
        """
        self.milvus_client = milvus_client
        self.mysql_client = mysql_client
        self.embedding_client = embedding_client
        self.load_threshold = load_threshold

    def recall(
        self,
        scenario: ScenarioContext,
        required_capabilities: Optional[List[str]] = None
    ) -> Optional[A2ARecallResult]:
        """
        召回A2A Agent - REQ-TP-04-02

        Args:
            scenario: 场景上下文
            required_capabilities: 需要的能力列表

        Returns:
            召回结果，如果没有匹配的Agent则返回None
        """
        logger.info(f"[A2AAgentRecaller] Recalling agent for scenario: {scenario.scenario_id}")

        if required_capabilities is None:
            required_capabilities = [scenario.scenario_id]

        # 1. 按能力查询Agent
        candidates = self._query_by_capabilities(required_capabilities)

        if not candidates:
            logger.warning(f"[A2AAgentRecaller] No agents found for capabilities: {required_capabilities}")
            return None

        # 2. 过滤高负载Agent
        candidates = [a for a in candidates if a.current_load < self.load_threshold]

        if not candidates:
            logger.warning("[A2AAgentRecaller] All agents are overloaded")
            return None

        # 3. 评分排序
        ranked = self._score_and_rank(scenario, candidates)

        if not ranked:
            return None

        # 4. 返回最佳Agent
        best_result = ranked[0]
        logger.info(f"[A2AAgentRecaller] Selected agent: {best_result.agent.agent_id}, score={best_result.score:.3f}")

        return best_result

    def _query_by_capabilities(
        self,
        capabilities: List[str]
    ) -> List[A2AAgentMetadata]:
        """按能力查询Agent - REQ-TP-04-02"""
        return self.mysql_client.get_agents_by_capabilities(capabilities)

    def _check_load(
        self,
        agent: A2AAgentMetadata
    ) -> float:
        """检查Agent负载 - REQ-TP-04-02"""
        # 这里可以实时查询Agent的负载
        # 目前使用数据库中存储的负载值
        return agent.current_load

    def _score_and_rank(
        self,
        scenario: ScenarioContext,
        candidates: List[A2AAgentMetadata]
    ) -> List[A2ARecallResult]:
        """评分排序 - REQ-TP-04-02"""
        results = []

        for agent in candidates:
            # 计算能力匹配得分
            capability_score = self._calculate_capability_score(scenario, agent)

            # 计算负载得分（负载越低得分越高）
            load_score = 1.0 - agent.current_load

            # 历史成功率
            success_rate_score = agent.success_rate

            # SLA得分
            sla_score = self._calculate_sla_score(agent)

            # 加权融合
            total_score = (
                self.CAPABILITY_WEIGHT * capability_score +
                self.LOAD_WEIGHT * load_score +
                self.SUCCESS_RATE_WEIGHT * success_rate_score +
                self.SLA_WEIGHT * sla_score
            )

            results.append(A2ARecallResult(
                agent=agent,
                score=total_score,
                capability_score=capability_score,
                load_score=load_score,
                success_rate_score=success_rate_score
            ))

        # 按得分排序
        results.sort(key=lambda x: x.score, reverse=True)
        return results

    def _calculate_capability_score(
        self,
        scenario: ScenarioContext,
        agent: A2AAgentMetadata
    ) -> float:
        """计算能力匹配得分"""
        # 检查Agent的能力是否覆盖场景需求
        scenario_keywords = {scenario.scenario_id.lower()}
        for part in scenario.scenario_id.split("_"):
            scenario_keywords.add(part.lower())

        agent_capabilities = set(cap.lower() for cap in agent.capabilities)

        if not scenario_keywords:
            return 0.5

        # 计算覆盖率
        matched = scenario_keywords & agent_capabilities
        return len(matched) / len(scenario_keywords)

    def _calculate_sla_score(self, agent: A2AAgentMetadata) -> float:
        """计算SLA得分"""
        # 基于延迟和可用性计算
        latency_score = max(0, 1 - agent.sla.p95_latency_ms / 10000)  # 10秒以内满分
        availability_score = agent.sla.availability

        return (latency_score + availability_score) / 2

    def create_task(
        self,
        scenario: ScenarioContext,
        agent: A2AAgentMetadata,
        sequence: int
    ) -> Task:
        """创建Agent调用任务 - REQ-TP-04-04"""
        task_id = f"task_{sequence:03d}"

        # 构建输入参数
        input_params = {
            "query": scenario.scenario_name,
            "context": {
                "scenario_id": scenario.scenario_id,
                "slots": scenario.slots
            }
        }

        # 构建参数绑定
        param_bindings = {
            "query": ParamBinding(
                source=ParamSource.SCENARIO_SLOT,
                slot_name="query",
                required=True
            ),
            "context": ParamBinding(
                source=ParamSource.CONTEXT,
                context_field="scenario",
                required=False
            )
        }

        # 构建执行配置
        execution_config = ExecutionConfig(
            timeout_ms=agent.execution_config.timeout_ms,
            fallback_strategy=FallbackStrategy(enabled=False)
        )

        return Task(
            task_id=task_id,
            sequence=sequence,
            task_type=TaskType.A2A_AGENT_CALL,
            scenario_id=scenario.scenario_id,
            scenario_name=scenario.scenario_name,
            description=f"调用Agent: {agent.agent_name}",
            target=TaskTarget(
                type="a2a_agent",
                agent_id=agent.agent_id,
                name=agent.agent_name,
                endpoint=agent.a2a_config.endpoint
            ),
            input_params=input_params,
            param_binding=param_bindings,
            expected_output=None,
            dependencies=[],
            execution_config=execution_config,
            priority=scenario.priority,
            optional=True,  # Agent调用通常是可选的
            is_shared=False
        )
