"""
执行计划生成器 - REQ-TP-06
"""
import logging
import uuid
from datetime import datetime
from typing import List, Optional

from ..models import (
    PlanningContext,
    ExecutionPlan,
    Task,
    TaskDependency,
    DependencyType,
    GlobalConfig,
    PlanningMetadata,
    PlanningStatus
)

logger = logging.getLogger(__name__)


class PlanGenerator:
    """执行计划生成器"""

    def __init__(self):
        pass

    def generate(
        self,
        context: PlanningContext,
        tasks: List[Task],
        shared_tasks: List[Task],
        global_config: Optional[GlobalConfig] = None
    ) -> ExecutionPlan:
        """
        生成执行计划 - REQ-TP-06-01

        Args:
            context: 规划上下文
            tasks: 任务列表
            shared_tasks: 公共任务列表
            global_config: 全局配置

        Returns:
            执行计划
        """
        logger.info(f"[PlanGenerator] Generating execution plan - tasks={len(tasks)}, shared_tasks={len(shared_tasks)}")

        # 1. 合并任务列表
        all_tasks = self._merge_tasks(tasks, shared_tasks)

        # 2. 分配任务序号
        all_tasks = self._assign_sequences(all_tasks)

        # 3. 构建任务依赖关系
        all_tasks = self._build_dependencies(all_tasks, shared_tasks)

        # 4. 配置异常处理
        all_tasks = self._configure_error_handling(all_tasks)

        # 5. 生成计划ID
        plan_id = self._generate_plan_id()

        # 6. 创建全局配置
        if global_config is None:
            global_config = GlobalConfig(
                execution_mode="sequential",
                timeout_ms=30000,
                stop_on_first_error=False
            )

        # 7. 创建元数据
        metadata = PlanningMetadata(
            total_tasks=len(all_tasks),
            shared_tasks=len(shared_tasks),
            scenarios_count=len(context.scenarios)
        )

        # 8. 构建执行计划
        plan = ExecutionPlan(
            plan_id=plan_id,
            request_id=context.request_id,
            session_id=context.session_id,
            user_id=context.user_id,
            version=1,
            status=PlanningStatus.READY,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            tasks=all_tasks,
            global_config=global_config,
            adjustment_history=[],
            metadata=metadata
        )

        logger.info(f"[PlanGenerator] Execution plan generated - plan_id={plan_id}, total_tasks={len(all_tasks)}")
        return plan

    def _merge_tasks(
        self,
        tasks: List[Task],
        shared_tasks: List[Task]
    ) -> List[Task]:
        """合并任务列表 - REQ-TP-06-01"""
        # 公共任务放在前面
        merged = list(shared_tasks) + list(tasks)

        logger.debug(f"[PlanGenerator] Merged {len(shared_tasks)} shared tasks and {len(tasks)} tasks")
        return merged

    def _assign_sequences(
        self,
        tasks: List[Task]
    ) -> List[Task]:
        """分配任务序号 - REQ-TP-06-01"""
        for i, task in enumerate(tasks):
            task.sequence = i
            task.task_id = f"task_{i:03d}"

        return tasks

    def _build_dependencies(
        self,
        tasks: List[Task],
        shared_tasks: List[Task]
    ) -> List[Task]:
        """构建任务依赖关系 - REQ-TP-06-03"""
        shared_task_ids = {t.task_id for t in shared_tasks}

        for task in tasks:
            if task.task_id in shared_task_ids:
                # 公共任务没有依赖
                continue

            # 检查参数绑定中是否有依赖其他任务的
            for param_name, binding in task.param_binding.items():
                if binding.source.value == "task_output" and binding.task_id:
                    # 确保依赖关系存在
                    existing_deps = {d.task_id for d in task.dependencies}
                    if binding.task_id not in existing_deps:
                        task.dependencies.append(TaskDependency(
                            task_id=binding.task_id,
                            dependency_type=DependencyType.STRONG,
                            wait_for_completion=True,
                            failure_handling="skip_task"
                        ))

            # 如果没有显式依赖，且存在公共任务，添加对公共任务的依赖
            if not task.dependencies and shared_tasks:
                for shared_task in shared_tasks:
                    task.dependencies.append(TaskDependency(
                        task_id=shared_task.task_id,
                        dependency_type=DependencyType.STRONG,
                        wait_for_completion=True,
                        failure_handling="skip_task"
                    ))

        return tasks

    def _configure_error_handling(
        self,
        tasks: List[Task]
    ) -> List[Task]:
        """配置异常处理 - REQ-TP-06-04"""
        for task in tasks:
            # 公共任务失败应该停止后续任务
            if task.is_shared:
                task.execution_config.error_handling.on_failure = "stop_all"

            # 可选任务失败可以继续
            if task.optional:
                task.execution_config.error_handling.on_failure = "continue"

        return tasks

    def _generate_plan_id(self) -> str:
        """生成计划ID"""
        date_str = datetime.now().strftime("%Y%m%d")
        unique_id = uuid.uuid4().hex[:8]
        return f"plan_{date_str}_{unique_id}"
