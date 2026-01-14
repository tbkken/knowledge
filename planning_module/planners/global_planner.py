"""
全局规划器 - REQ-TP-02
"""
import logging
from typing import List, Dict, Tuple, Optional, Set
from collections import defaultdict

from ..models import (
    ScenarioContext,
    Task,
    TaskType,
    TaskTarget,
    TaskDependency,
    DependencyType,
    ExecutionConfig
)

logger = logging.getLogger(__name__)


class ScenarioDependency:
    """场景依赖关系"""

    def __init__(
        self,
        scenario_id: str,
        depends_on: str,
        dependency_type: str,
        required_output: str,
        target_slot: str
    ):
        self.scenario_id = scenario_id
        self.depends_on = depends_on
        self.dependency_type = dependency_type
        self.required_output = required_output
        self.target_slot = target_slot

    def __repr__(self):
        return f"ScenarioDependency({self.depends_on} -> {self.scenario_id})"


class GlobalPlanner:
    """全局规划器"""

    def __init__(self):
        # 可以预定义一些场景间的依赖关系
        self.known_dependencies = {
            # 场景ID -> 需要的输入
            "phone_price_comparison": ["product_id"],
            "promotion_query": ["product_id"],
            "stock_query": ["product_id"],
            "product_spec_query": ["product_id"],
        }

        # 可以输出product_id的场景
        self.product_id_providers = ["product_spec_query", "common"]

    def plan(
        self,
        scenarios: List[ScenarioContext]
    ) -> Tuple[List[ScenarioContext], List[ScenarioDependency], List[Task]]:
        """
        执行全局规划

        Args:
            scenarios: 场景列表

        Returns:
            (排序后的场景列表, 依赖关系列表, 公共任务列表)
        """
        logger.info(f"[GlobalPlanner] Starting global planning - scenarios_count={len(scenarios)}")

        # 1. 分析依赖关系
        dependencies = self._analyze_dependencies(scenarios)
        logger.debug(f"[GlobalPlanner] Found {len(dependencies)} dependencies")

        # 2. 检测循环依赖
        if self._detect_circular_dependencies(dependencies, scenarios):
            logger.error("[GlobalPlanner] Circular dependency detected!")
            # 清除所有依赖，回退到原始顺序
            dependencies = []

        # 3. 识别公共任务
        shared_tasks = self._identify_shared_tasks(scenarios)
        logger.info(f"[GlobalPlanner] Identified {len(shared_tasks)} shared tasks")

        # 4. 拓扑排序
        sorted_scenarios = self._topological_sort(scenarios, dependencies)

        # 5. 按优先级微调
        sorted_scenarios = self._sort_by_priority(sorted_scenarios)

        logger.info(f"[GlobalPlanner] Global planning completed - sorted_scenarios={[s.scenario_id for s in sorted_scenarios]}")
        return sorted_scenarios, dependencies, shared_tasks

    def _analyze_dependencies(
        self,
        scenarios: List[ScenarioContext]
    ) -> List[ScenarioDependency]:
        """分析依赖关系 - REQ-TP-02-02"""
        dependencies = []
        scenario_ids = {s.scenario_id for s in scenarios}

        # 检查每个场景是否需要从其他场景获取输入
        for scenario in scenarios:
            scenario_id = scenario.scenario_id

            # 检查槽位来源
            for slot_name, slot_source in scenario.slot_sources.items():
                if isinstance(slot_source, dict):
                    source_type = slot_source.get("source", "")
                    # 如果槽位来自其他任务输出
                    if source_type == "task_output":
                        source_scenario = slot_source.get("scenario_id")
                        if source_scenario and source_scenario in scenario_ids:
                            dependencies.append(ScenarioDependency(
                                scenario_id=scenario_id,
                                depends_on=source_scenario,
                                dependency_type="data",
                                required_output=slot_source.get("output_field", ""),
                                target_slot=slot_name
                            ))

            # 检查显式依赖
            if scenario.dependencies:
                for dep_seq in scenario.dependencies:
                    # 找到对应sequence的场景
                    for other in scenarios:
                        if other.sequence == dep_seq and other.scenario_id != scenario_id:
                            dependencies.append(ScenarioDependency(
                                scenario_id=scenario_id,
                                depends_on=other.scenario_id,
                                dependency_type="explicit",
                                required_output="",
                                target_slot=""
                            ))

        return dependencies

    def _detect_circular_dependencies(
        self,
        dependencies: List[ScenarioDependency],
        scenarios: List[ScenarioContext]
    ) -> bool:
        """检测循环依赖 - REQ-TP-02-02"""
        # 构建邻接表
        graph = defaultdict(list)
        for dep in dependencies:
            graph[dep.depends_on].append(dep.scenario_id)

        # DFS检测环
        scenario_ids = {s.scenario_id for s in scenarios}
        visited = set()
        rec_stack = set()

        def has_cycle(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in graph[node]:
                if neighbor not in visited:
                    if has_cycle(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node)
            return False

        for scenario_id in scenario_ids:
            if scenario_id not in visited:
                if has_cycle(scenario_id):
                    return True

        return False

    def _topological_sort(
        self,
        scenarios: List[ScenarioContext],
        dependencies: List[ScenarioDependency]
    ) -> List[ScenarioContext]:
        """拓扑排序 - REQ-TP-02-01"""
        # 构建入度表和邻接表
        in_degree = {s.scenario_id: 0 for s in scenarios}
        graph = defaultdict(list)

        for dep in dependencies:
            if dep.scenario_id in in_degree:
                in_degree[dep.scenario_id] += 1
                graph[dep.depends_on].append(dep.scenario_id)

        # Kahn算法
        queue = [sid for sid, degree in in_degree.items() if degree == 0]
        sorted_ids = []

        while queue:
            # 优先选择优先级高的
            queue.sort(key=lambda sid: next(
                (s.priority for s in scenarios if s.scenario_id == sid),
                0
            ), reverse=True)

            node = queue.pop(0)
            sorted_ids.append(node)

            for neighbor in graph[node]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        # 将排序结果映射回场景对象
        id_to_scenario = {s.scenario_id: s for s in scenarios}
        sorted_scenarios = [id_to_scenario[sid] for sid in sorted_ids if sid in id_to_scenario]

        # 添加任何遗漏的场景（处理依赖分析可能遗漏的情况）
        sorted_set = set(sorted_ids)
        for scenario in scenarios:
            if scenario.scenario_id not in sorted_set:
                sorted_scenarios.append(scenario)

        return sorted_scenarios

    def _identify_shared_tasks(
        self,
        scenarios: List[ScenarioContext]
    ) -> List[Task]:
        """识别公共任务 - REQ-TP-02-03"""
        shared_tasks = []

        # 检查是否有多个场景需要相同的基础数据
        # 例如：多个场景都需要 product_id

        # 统计各场景需要的公共输入
        common_needs = defaultdict(list)

        for scenario in scenarios:
            for slot_name, slot_value in scenario.slots.items():
                if slot_name in ["product_model", "product_name"]:
                    common_needs["product_basic_info"].append(scenario.scenario_id)

        # 如果超过1个场景需要相同的基础信息，创建公共任务
        for need_type, needing_scenarios in common_needs.items():
            if len(needing_scenarios) > 1:
                logger.info(f"[GlobalPlanner] Creating shared task for {need_type}, needed by {needing_scenarios}")

                # 从第一个场景获取参数
                first_scenario = next(s for s in scenarios if s.scenario_id == needing_scenarios[0])

                shared_task = Task(
                    task_id="task_000",
                    sequence=0,
                    task_type=TaskType.MCP_TOOL_CALL,
                    scenario_id="common",
                    scenario_name="公共任务",
                    description=f"获取{need_type}（公共任务，被{len(needing_scenarios)}个场景复用）",
                    target=TaskTarget(
                        type="mcp_tool",
                        tool_id=f"mcp.huawei_mall.get_{need_type}",
                        name=f"获取{need_type}",
                        mcp_config={
                            "server": "huawei_mall_mcp_server",
                            "method": "tools/call",
                            "tool_name": f"get_{need_type}"
                        }
                    ),
                    input_params={
                        "product_model": first_scenario.slots.get("product_model", "")
                    },
                    param_binding={},
                    expected_output=None,
                    dependencies=[],
                    execution_config=ExecutionConfig(),
                    priority=10,
                    optional=False,
                    is_shared=True
                )
                shared_tasks.append(shared_task)

        return shared_tasks

    def _sort_by_priority(
        self,
        scenarios: List[ScenarioContext]
    ) -> List[ScenarioContext]:
        """按优先级排序 - REQ-TP-02-01"""
        # 在保持依赖顺序的前提下，按优先级微调
        # 由于拓扑排序已经考虑了优先级，这里只做简单的稳定排序
        return sorted(scenarios, key=lambda s: (-s.priority, s.sequence))
