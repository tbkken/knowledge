"""
业务逻辑校验与澄清模块
"""
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from ..models import (
    ScenarioSchema,
    SlotDefinition,
    BusinessRule,
    EntityStatus,
    ClarificationContext,
    ClarificationOption
)
from .entity_linker import EntityLinkingResult

logger = logging.getLogger(__name__)


class ValidationResult:
    """校验结果"""

    def __init__(
        self,
        is_valid: bool,
        missing_slots: Optional[List[str]] = None,
        invalid_slots: Optional[Dict[str, str]] = None,
        ambiguous_slots: Optional[Dict[str, List[Any]]] = None,
        rule_violations: Optional[List[str]] = None
    ):
        self.is_valid = is_valid
        self.missing_slots = missing_slots or []
        self.invalid_slots = invalid_slots or {}
        self.ambiguous_slots = ambiguous_slots or {}
        self.rule_violations = rule_violations or []

    def needs_clarification(self) -> bool:
        """是否需要澄清"""
        return bool(
            self.missing_slots or
            self.invalid_slots or
            self.ambiguous_slots or
            self.rule_violations
        )


class Validator:
    """校验器"""

    def __init__(self):
        pass

    def validate(
        self,
        scenario: ScenarioSchema,
        slots: Dict[str, Any],
        entity_linking_results: Optional[Dict[str, EntityLinkingResult]] = None
    ) -> ValidationResult:
        """
        执行完整校验

        Args:
            scenario: 场景配置
            slots: 槽位字典
            entity_linking_results: 实体对齐结果

        Returns:
            校验结果
        """
        logger.info(f"[Validator] Start validation for scenario: {scenario.scenario_id}")
        logger.debug(f"[Validator] Slots to validate: {list(slots.keys())}")

        missing_slots = []
        invalid_slots = {}
        ambiguous_slots = {}
        rule_violations = []

        # 1. Schema完整性校验
        logger.debug(f"[Validator] Step 1: Schema completeness check")
        for slot_def in scenario.get_required_slots():
            if slot_def.name not in slots or slots[slot_def.name] is None:
                missing_slots.append(slot_def.name)
                logger.warning(f"[Validator] Missing required slot: {slot_def.name}")

        # 2. 检查实体歧义
        if entity_linking_results:
            for slot_name, linking_result in entity_linking_results.items():
                if linking_result.status == EntityStatus.AMBIGUOUS:
                    ambiguous_slots[slot_name] = [
                        c.to_dict() for c in linking_result.candidates
                    ]

        # 3. 槽位级别校验
        for slot_def in scenario.slots:
            if slot_def.name not in slots:
                continue

            value = slots[slot_def.name]
            validation_error = self._validate_slot(slot_def, value)
            if validation_error:
                invalid_slots[slot_def.name] = validation_error

        # 4. 业务规则校验
        for rule in scenario.business_rules:
            violation = self._validate_business_rule(rule, slots)
            if violation:
                rule_violations.append(violation)

        is_valid = not (
            missing_slots or
            invalid_slots or
            ambiguous_slots or
            rule_violations
        )

        return ValidationResult(
            is_valid=is_valid,
            missing_slots=missing_slots,
            invalid_slots=invalid_slots,
            ambiguous_slots=ambiguous_slots,
            rule_violations=rule_violations
        )

    def _validate_slot(
        self,
        slot_def: SlotDefinition,
        value: Any
    ) -> Optional[str]:
        """槽位级别校验"""
        if not slot_def.validation:
            return None

        validation = slot_def.validation

        # 正则校验
        if validation.pattern:
            if not re.match(validation.pattern, str(value)):
                return f"{slot_def.name}格式不正确"

        # 范围校验
        if validation.min_value is not None:
            try:
                if float(value) < validation.min_value:
                    return f"{slot_def.name}不能小于{validation.min_value}"
            except (ValueError, TypeError):
                pass

        if validation.max_value is not None:
            try:
                if float(value) > validation.max_value:
                    return f"{slot_def.name}不能大于{validation.max_value}"
            except (ValueError, TypeError):
                pass

        return None

    def _validate_business_rule(
        self,
        rule: BusinessRule,
        slots: Dict[str, Any]
    ) -> Optional[str]:
        """业务规则校验"""
        try:
            # 简单的表达式求值（实际应使用安全的表达式引擎）
            # 这里只做示例
            if rule.rule_type == "exclusion":
                # 互斥规则
                if self._check_exclusion(rule.condition, slots):
                    return rule.error_message

            elif rule.rule_type == "dependency":
                # 依赖规则
                if self._check_dependency(rule.condition, slots):
                    return rule.error_message

            elif rule.rule_type == "range":
                # 范围规则
                if self._check_range(rule.condition, slots):
                    return rule.error_message

        except Exception as e:
            logger.error(f"Business rule validation failed: {e}")

        return None

    def _check_exclusion(self, condition: str, slots: Dict[str, Any]) -> bool:
        """检查互斥规则"""
        # 简化实现，实际应使用表达式解析器
        # 例如: "product_model.brand == 'Apple' AND platform == 'GooglePlay'"
        return False

    def _check_dependency(self, condition: str, slots: Dict[str, Any]) -> bool:
        """检查依赖规则"""
        return False

    def _check_range(self, condition: str, slots: Dict[str, Any]) -> bool:
        """检查范围规则"""
        return False


class Clarifier:
    """澄清器"""

    def __init__(self):
        self.validator = Validator()

    def generate_clarification(
        self,
        scenario: ScenarioSchema,
        validation_result: ValidationResult,
        entity_linking_results: Optional[Dict[str, EntityLinkingResult]] = None
    ) -> Optional[ClarificationContext]:
        """
        生成澄清上下文

        Args:
            scenario: 场景配置
            validation_result: 校验结果
            entity_linking_results: 实体对齐结果

        Returns:
            澄清上下文
        """
        if not validation_result.needs_clarification():
            return None

        # 按优先级处理澄清
        # 1. INVALID_LOGIC（逻辑错误，优先级最高）
        if validation_result.rule_violations:
            return self._create_logic_clarification(
                scenario,
                validation_result.rule_violations[0]
            )

        # 2. AMBIGUOUS（实体歧义）
        if validation_result.ambiguous_slots:
            slot_name = list(validation_result.ambiguous_slots.keys())[0]
            candidates = validation_result.ambiguous_slots[slot_name]
            return self._create_ambiguity_clarification(
                scenario,
                slot_name,
                candidates
            )

        # 3. MISSING_SLOT（缺必填项）
        if validation_result.missing_slots:
            slot_name = validation_result.missing_slots[0]
            return self._create_missing_slot_clarification(
                scenario,
                slot_name
            )

        return None

    def _create_logic_clarification(
        self,
        scenario: ScenarioSchema,
        error_message: str
    ) -> ClarificationContext:
        """创建逻辑错误澄清"""
        return ClarificationContext(
            clarification_type="INVALID_LOGIC",
            scenario_id=scenario.scenario_id,
            message=error_message,
            options=None,
            allow_free_text=True
        )

    def _create_ambiguity_clarification(
        self,
        scenario: ScenarioSchema,
        slot_name: str,
        candidates: List[Dict[str, Any]]
    ) -> ClarificationContext:
        """创建歧义澄清"""
        slot_def = scenario.get_slot(slot_name)
        message = f"您提到的内容有多个可能的匹配，请问您指的是："

        options = [
            ClarificationOption(
                id=str(i),
                label=candidate.get("name", ""),
                value=candidate.get("entity_id")
            )
            for i, candidate in enumerate(candidates[:4])  # 最多4个选项
        ]

        return ClarificationContext(
            clarification_type="AMBIGUOUS",
            slot_name=slot_name,
            scenario_id=scenario.scenario_id,
            message=message,
            options=options,
            allow_free_text=False
        )

    def _create_missing_slot_clarification(
        self,
        scenario: ScenarioSchema,
        slot_name: str
    ) -> ClarificationContext:
        """创建缺失槽位澄清"""
        slot_def = scenario.get_slot(slot_name)
        message = slot_def.prompt_on_missing if slot_def and slot_def.prompt_on_missing else f"请问{slot_name}是什么？"

        options = None
        if slot_def and slot_def.options:
            options = [
                ClarificationOption(
                    id=str(i),
                    label=option,
                    value=option
                )
                for i, option in enumerate(slot_def.options)
            ]

        return ClarificationContext(
            clarification_type="MISSING_SLOT",
            slot_name=slot_name,
            scenario_id=scenario.scenario_id,
            message=message,
            options=options,
            allow_free_text=True
        )
