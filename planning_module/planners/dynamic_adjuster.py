"""
动态调整器 - REQ-TP-07
"""
import logging
from datetime import datetime
from typing import Optional, Tuple, List
from copy import deepcopy

from ..models import (
    ExecutionPlan,
    Task,
    TaskStatus,
    PlanningStatus,
    AdjustmentRecord,
    AdjustmentChange,
    FailureHandling
)

logger = logging.getLogger(__name__)


class AdjustmentTrigger:
    """调整触发器"""
    TASK_FAILED = "task_failed"
    TASK_TIMEOUT = "task_timeout"
    RETURN_ABNORMAL = "return_abnormal"
    NEW_INFO = "new_info"
    USER_INTERVENTION = "user_intervention"


class AdjustmentStrategy:
    """调整策略"""
    RETRY = "retry"
    SWITCH_FALLBACK = "switch_fallback"
    ADD_TASK = "add_task"
    SKIP_TASK = "skip_task"
    ADJUST_PARAM = "adjust_param"
    STOP_SCENARIO = "stop_scenario"
    STOP_ALL = "stop_all"


class DynamicAdjuster:
    """动态调整器"""

    MAX_VERSIONS = 10

    def __init__(self):
        pass

    def adjust(
        self,
        plan: ExecutionPlan,
        trigger: str,
        trigger_details: dict,
        failed_task: Optional[Task] = None
    ) -> Tuple[ExecutionPlan, bool]:
        """
        调整执行计划 - REQ-TP-07-02

        Args:
            plan: 当前执行计划
            trigger: 触发原因
            trigger_details: 触发详情
            failed_task: 失败的任务

        Returns:
            (调整后的计划, 是否成功调整)
        """
        logger.info(f"[DynamicAdjuster] Adjusting plan - plan_id={plan.plan_id}, trigger={trigger}")

        # 1. 选择调整策略
        strategy = self._select_strategy(trigger, failed_task)
        logger.info(f"[DynamicAdjuster] Selected strategy: {strategy}")

        # 2. 创建计划副本
        new_plan = deepcopy(plan)
        changes = []

        # 3. 应用调整策略
        success = False

        if strategy == AdjustmentStrategy.RETRY:
            success = self._apply_retry(new_plan, failed_task, changes)

        elif strategy == AdjustmentStrategy.SWITCH_FALLBACK:
            success = self._apply_fallback(new_plan, failed_task, changes)

        elif strategy == AdjustmentStrategy.SKIP_TASK:
            success = self._apply_skip(new_plan, failed_task, changes)

        elif strategy == AdjustmentStrategy.STOP_SCENARIO:
            success = self._apply_stop_scenario(new_plan, failed_task, changes)

        elif strategy == AdjustmentStrategy.STOP_ALL:
            success = self._apply_stop_all(new_plan, changes)

        else:
            logger.warning(f"[DynamicAdjuster] Unknown strategy: {strategy}")
            return plan, False

        if not success:
            logger.warning("[DynamicAdjuster] Adjustment failed")
            return plan, False

        # 4. 创建新版本
        new_plan = self._create_new_version(
            new_plan,
            strategy,
            changes,
            trigger,
            trigger_details
        )

        logger.info(f"[DynamicAdjuster] Plan adjusted - new_version={new_plan.version}")
        return new_plan, True

    def _select_strategy(
        self,
        trigger: str,
        failed_task: Optional[Task]
    ) -> str:
        """选择调整策略 - REQ-TP-07-02"""
        # 根据触发类型和任务配置选择策略

        if trigger == AdjustmentTrigger.USER_INTERVENTION:
            return AdjustmentStrategy.ADJUST_PARAM

        if not failed_task:
            return AdjustmentStrategy.STOP_ALL

        # 检查是否可以重试
        retry_policy = failed_task.execution_config.retry_policy
        if retry_policy.max_attempts > 0:
            # 检查当前重试次数（需要从外部传入或记录）
            return AdjustmentStrategy.RETRY

        # 检查是否有降级方案
        fallback = failed_task.execution_config.fallback_strategy
        if fallback.enabled and (fallback.fallback_tool_id or fallback.fallback_task_id):
            return AdjustmentStrategy.SWITCH_FALLBACK

        # 检查任务是否可选
        if failed_task.optional:
            return AdjustmentStrategy.SKIP_TASK

        # 检查失败处理策略
        error_handling = failed_task.execution_config.error_handling
        if error_handling.on_failure == FailureHandling.CONTINUE:
            return AdjustmentStrategy.SKIP_TASK
        elif error_handling.on_failure == FailureHandling.SKIP_SCENARIO:
            return AdjustmentStrategy.STOP_SCENARIO
        else:
            return AdjustmentStrategy.STOP_ALL

    def _apply_retry(
        self,
        plan: ExecutionPlan,
        task: Task,
        changes: List[AdjustmentChange]
    ) -> bool:
        """应用重试策略"""
        if not task:
            return False

        # 找到任务并重置状态
        for t in plan.tasks:
            if t.task_id == task.task_id:
                old_status = t.status
                t.status = TaskStatus.PENDING

                changes.append(AdjustmentChange(
                    type="task_updated",
                    task_id=t.task_id,
                    field="status",
                    old_value=old_status.value,
                    new_value=TaskStatus.PENDING.value
                ))
                return True

        return False

    def _apply_fallback(
        self,
        plan: ExecutionPlan,
        task: Task,
        changes: List[AdjustmentChange]
    ) -> bool:
        """应用降级策略 - REQ-TP-08-01"""
        if not task:
            return False

        fallback = task.execution_config.fallback_strategy
        if not fallback.enabled:
            return False

        for t in plan.tasks:
            if t.task_id == task.task_id:
                # 更新工具ID
                old_tool_id = t.target.tool_id
                new_tool_id = fallback.fallback_tool_id

                if new_tool_id:
                    t.target.tool_id = new_tool_id
                    t.status = TaskStatus.PENDING

                    changes.append(AdjustmentChange(
                        type="task_updated",
                        task_id=t.task_id,
                        field="target.tool_id",
                        old_value=old_tool_id,
                        new_value=new_tool_id
                    ))

                    # 禁用降级策略，避免无限降级
                    t.execution_config.fallback_strategy.enabled = False

                    return True

        return False

    def _apply_skip(
        self,
        plan: ExecutionPlan,
        task: Task,
        changes: List[AdjustmentChange]
    ) -> bool:
        """应用跳过策略"""
        if not task:
            return False

        for t in plan.tasks:
            if t.task_id == task.task_id:
                old_status = t.status
                t.status = TaskStatus.SKIPPED

                changes.append(AdjustmentChange(
                    type="task_updated",
                    task_id=t.task_id,
                    field="status",
                    old_value=old_status.value,
                    new_value=TaskStatus.SKIPPED.value
                ))
                return True

        return False

    def _apply_stop_scenario(
        self,
        plan: ExecutionPlan,
        task: Task,
        changes: List[AdjustmentChange]
    ) -> bool:
        """应用停止场景策略"""
        if not task:
            return False

        scenario_id = task.scenario_id

        for t in plan.tasks:
            if t.scenario_id == scenario_id and t.status == TaskStatus.PENDING:
                old_status = t.status
                t.status = TaskStatus.SKIPPED

                changes.append(AdjustmentChange(
                    type="task_updated",
                    task_id=t.task_id,
                    field="status",
                    old_value=old_status.value,
                    new_value=TaskStatus.SKIPPED.value
                ))

        return True

    def _apply_stop_all(
        self,
        plan: ExecutionPlan,
        changes: List[AdjustmentChange]
    ) -> bool:
        """应用停止所有策略"""
        plan.status = PlanningStatus.FAILED

        for t in plan.tasks:
            if t.status == TaskStatus.PENDING:
                old_status = t.status
                t.status = TaskStatus.SKIPPED

                changes.append(AdjustmentChange(
                    type="task_updated",
                    task_id=t.task_id,
                    field="status",
                    old_value=old_status.value,
                    new_value=TaskStatus.SKIPPED.value
                ))

        return True

    def _create_new_version(
        self,
        plan: ExecutionPlan,
        adjustment: str,
        changes: List[AdjustmentChange],
        trigger: str,
        trigger_details: dict
    ) -> ExecutionPlan:
        """创建新版本 - REQ-TP-07-03"""
        # 增加版本号
        plan.version += 1
        plan.updated_at = datetime.now()

        # 如果超过最大版本数，删除最早的记录
        if len(plan.adjustment_history) >= self.MAX_VERSIONS:
            plan.adjustment_history = plan.adjustment_history[-(self.MAX_VERSIONS - 1):]

        # 添加调整记录
        record = AdjustmentRecord(
            version=plan.version,
            timestamp=datetime.now(),
            trigger=trigger,
            trigger_details=trigger_details,
            adjustment=adjustment,
            changes=changes
        )
        plan.adjustment_history.append(record)

        return plan

    def rollback(
        self,
        plan: ExecutionPlan,
        target_version: int
    ) -> Optional[ExecutionPlan]:
        """
        回滚到指定版本 - REQ-TP-07-04

        注意：这是一个简化实现，实际回滚需要更复杂的状态管理
        """
        logger.warning(f"[DynamicAdjuster] Rollback requested to version {target_version}, but not supported")
        # 回滚功能在需求中是P2可选，这里仅记录日志
        return None
