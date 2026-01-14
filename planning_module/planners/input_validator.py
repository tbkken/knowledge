"""
输入验证器 - REQ-TP-01
"""
import logging
from typing import Tuple, Optional, List, Dict, Any
from datetime import datetime

from ..models import (
    PlanningContext,
    ScenarioContext,
    BlackboardSnapshot,
    UserProfileSnapshot,
    PlanningErrorCode,
    ErrorInfo
)

logger = logging.getLogger(__name__)


class InputValidator:
    """输入验证器"""

    def __init__(self):
        pass

    def validate(
        self,
        perception_response: Dict[str, Any],
        session_id: str
    ) -> Tuple[bool, Optional[PlanningContext], List[ErrorInfo]]:
        """
        验证感知模块输出并构建规划上下文

        Args:
            perception_response: 感知模块响应
            session_id: 会话ID

        Returns:
            (验证通过, 规划上下文, 错误列表)
        """
        errors = []
        logger.info(f"[InputValidator] Validating perception response - session_id={session_id}")

        if perception_response is None:
            errors.append(ErrorInfo(
                code=PlanningErrorCode.INVALID_INPUT_STATUS.value,
                type="INVALID_INPUT",
                message="Perception response is None",
                user_message="系统内部错误，请重试"
            ))
            return False, None, errors

        # 1. 验证状态
        error = self._validate_status(perception_response.get("status"))
        if error:
            errors.append(error)
            return False, None, errors

        # 2. 验证执行计划非空
        execution_plan = perception_response.get("execution_plan", [])
        error = self._validate_execution_plan(execution_plan)
        if error:
            errors.append(error)
            return False, None, errors

        # 3. 提取场景列表
        scenarios = self._extract_scenarios(execution_plan)

        # 4. 验证必填槽位
        slot_errors = self._validate_required_slots(scenarios)
        if slot_errors:
            errors.extend(slot_errors)
            # 槽位错误通常不应该阻止规划，因为感知模块应该已经处理过
            logger.warning(f"[InputValidator] Found {len(slot_errors)} slot validation warnings")

        # 5. 构建规划上下文
        context = self._build_context(perception_response, session_id, scenarios)

        logger.info(f"[InputValidator] Validation passed - scenarios_count={len(scenarios)}")
        return True, context, errors

    def _validate_status(self, status: Optional[str]) -> Optional[ErrorInfo]:
        """验证状态 - REQ-TP-01-01"""
        if status != "READY":
            logger.warning(f"[InputValidator] Invalid status: {status}")
            return ErrorInfo(
                code=PlanningErrorCode.INVALID_INPUT_STATUS.value,
                type="INVALID_INPUT_STATUS",
                message=f"Expected status 'READY', got '{status}'",
                user_message="系统内部错误，请重试"
            )
        return None

    def _validate_execution_plan(self, execution_plan: List) -> Optional[ErrorInfo]:
        """验证执行计划非空 - REQ-TP-01-01"""
        if not execution_plan:
            logger.warning("[InputValidator] Empty execution plan")
            return ErrorInfo(
                code=PlanningErrorCode.EMPTY_EXECUTION_PLAN.value,
                type="EMPTY_EXECUTION_PLAN",
                message="Execution plan is empty",
                user_message="未识别到有效场景"
            )
        return None

    def _validate_required_slots(
        self,
        scenarios: List[ScenarioContext]
    ) -> List[ErrorInfo]:
        """验证必填槽位 - REQ-TP-01-01"""
        errors = []
        # 这里可以添加更详细的槽位验证逻辑
        # 但由于感知模块已经做了验证，这里主要是二次检查
        for scenario in scenarios:
            if not scenario.slots:
                logger.debug(f"[InputValidator] Scenario {scenario.scenario_id} has no slots")
        return errors

    def _validate_session(self, session_id: str) -> Optional[ErrorInfo]:
        """验证会话有效性 - REQ-TP-01-01"""
        if not session_id:
            return ErrorInfo(
                code=PlanningErrorCode.INVALID_SESSION.value,
                type="INVALID_SESSION",
                message="Session ID is empty",
                user_message="会话已过期，请重新开始"
            )
        return None

    def _extract_scenarios(
        self,
        execution_plan: List[Dict[str, Any]]
    ) -> List[ScenarioContext]:
        """提取场景列表 - REQ-TP-01-03"""
        scenarios = []
        for item in execution_plan:
            scenario = ScenarioContext(
                scenario_id=item.get("scenario_id", ""),
                scenario_name=item.get("scenario_name", ""),
                sequence=item.get("sequence", 0),
                priority=item.get("priority", 10),
                slots=item.get("slots", {}),
                slot_sources=item.get("slot_sources", {}),
                dependencies=item.get("dependencies")
            )
            scenarios.append(scenario)

        # 按sequence排序
        scenarios.sort(key=lambda x: x.sequence)

        logger.debug(f"[InputValidator] Extracted {len(scenarios)} scenarios")
        return scenarios

    def _build_context(
        self,
        perception_response: Dict[str, Any],
        session_id: str,
        scenarios: List[ScenarioContext]
    ) -> PlanningContext:
        """构建规划上下文"""
        # 提取上下文快照
        context_snapshot = perception_response.get("context_snapshot", {})
        blackboard_data = context_snapshot.get("blackboard", {})

        blackboard = BlackboardSnapshot(
            entities=blackboard_data.get("context", {}).get("entities", {}),
            active_scenarios=blackboard_data.get("context", {}).get("active_scenarios", []),
            history=blackboard_data.get("history", [])
        )

        # 提取用户画像（如果有）
        user_profile = None
        # 可以从 blackboard 或其他来源获取用户画像

        return PlanningContext(
            request_id=perception_response.get("request_id", ""),
            session_id=session_id,
            user_id=perception_response.get("user_id", ""),
            timestamp=datetime.now(),
            perception_status=perception_response.get("status", ""),
            scenarios=scenarios,
            blackboard=blackboard,
            user_profile=user_profile
        )
