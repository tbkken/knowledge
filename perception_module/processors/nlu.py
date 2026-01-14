"""
NLU模块 - 意图识别与槽位提取
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from ..models import ScenarioSchema, SlotSource, Blackboard, UserProfile
from ..services import LLMClient

logger = logging.getLogger(__name__)


class IntentRecognitionResult:
    """意图识别结果"""

    def __init__(self, scenario_id: str, confidence: float):
        self.scenario_id = scenario_id
        self.confidence = confidence


class SlotExtractionResult:
    """槽位提取结果"""

    def __init__(
        self,
        slot_name: str,
        value: Any,
        source: SlotSource,
        confidence: float,
        original_text: Optional[str] = None
    ):
        self.slot_name = slot_name
        self.value = value
        self.source = source
        self.confidence = confidence
        self.original_text = original_text


class ScenarioRecognitionResult:
    """场景识别结果"""

    def __init__(
        self,
        scenario: ScenarioSchema,
        confidence: float,
        slots: Dict[str, SlotExtractionResult]
    ):
        self.scenario = scenario
        self.confidence = confidence
        self.slots = slots


class NLUProcessor:
    """NLU处理器"""

    def __init__(
        self,
        llm_client: LLMClient,
        scenarios: List[ScenarioSchema],
        confidence_threshold: float = 0.7
    ):
        self.llm_client = llm_client
        self.scenarios = {s.scenario_id: s for s in scenarios}
        self.confidence_threshold = confidence_threshold

    def process(
        self,
        user_input: str,
        blackboard: Blackboard,
        user_profile: UserProfile
    ) -> List[ScenarioRecognitionResult]:
        """
        执行NLU处理

        Args:
            user_input: 用户输入
            blackboard: 会话状态
            user_profile: 用户画像

        Returns:
            场景识别结果列表
        """
        logger.info(f"[NLU] Start NLU processing - input_length={len(user_input)}")
        logger.debug(f"[NLU] User input: {user_input} ")

        # 1. 意图识别
        logger.debug(f"[NLU] Step 1: Intent recognition")
        intent_results = self._recognize_intents(user_input, blackboard)
        logger.info(f"[NLU] Intent recognition completed - {len(intent_results)} intents found")
        for intent in intent_results:
            logger.debug(f"[NLU] Intent: {intent.scenario_id} (confidence={intent.confidence:.2f})")

        # 2. 对每个识别到的意图进行槽位提取
        logger.debug(f"[NLU] Step 2: Slot extraction")
        scenario_results = []
        for intent_result in intent_results:
            if intent_result.confidence < self.confidence_threshold:
                logger.debug(f"[NLU] Intent confidence too low: {intent_result.scenario_id} ({intent_result.confidence:.2f} < {self.confidence_threshold})")
                continue

            scenario = self.scenarios.get(intent_result.scenario_id)
            if not scenario or not scenario.enabled:
                logger.warning(f"[NLU] Scenario not found or disabled: {intent_result.scenario_id}")
                continue

            logger.debug(f"[NLU] Extracting slots for scenario: {intent_result.scenario_id}")
            # 提取槽位
            slots = self._extract_slots(
                user_input,
                scenario,
                blackboard,
                user_profile
            )
            logger.info(f"[NLU] Slots extracted for {intent_result.scenario_id} - {len(slots)} slots")
            for slot_name, slot_result in slots.items():
                logger.debug(f"[NLU]   - {slot_name}: {slot_result.value} (source={slot_result.source.value}, confidence={slot_result.confidence:.2f})")

            scenario_result = ScenarioRecognitionResult(
                scenario=scenario,
                confidence=intent_result.confidence,
                slots=slots
            )
            scenario_results.append(scenario_result)

        logger.info(f"[NLU] NLU processing completed - {len(scenario_results)} scenarios recognized")
        return scenario_results

    def _recognize_intents(
        self,
        user_input: str,
        blackboard: Blackboard
    ) -> List[IntentRecognitionResult]:
        """意图识别"""
        logger.debug(f"[NLU] Building context for intent recognition")
        # 构建上下文
        context = self._build_context(blackboard)

        # 获取启用的场景列表
        enabled_scenarios = [
            f"{s.scenario_id}: {s.name} - {s.description}"
            for s in self.scenarios.values()
            if s.enabled
        ]
        logger.debug(f"[NLU] Enabled scenarios: {len(enabled_scenarios)}")

        # 调用LLM进行意图识别
        logger.debug(f"[NLU] Calling LLM for intent recognition")
        result = self.llm_client.detect_intent(
            user_input,
            context,
            enabled_scenarios
        )

        intent_results = []
        if result and "intents" in result:
            logger.debug(f"[NLU] LLM returned {len(result['intents'])} intents")
            for intent in result["intents"]:
                intent_results.append(IntentRecognitionResult(
                    scenario_id=intent["scenario_id"],
                    confidence=intent["confidence"]
                ))
                logger.debug(f"[NLU] LLM intent: {intent['scenario_id']} (confidence={intent['confidence']:.2f})")
        else:
            logger.warning(f"[NLU] LLM intent recognition failed or returned empty result")

        # 如果LLM识别失败，尝试规则匹配
        if not intent_results:
            logger.info(f"[NLU] Falling back to rule-based intent recognition")
            intent_results = self._rule_based_intent_recognition(user_input)

        return intent_results

    def _rule_based_intent_recognition(self, user_input: str) -> List[IntentRecognitionResult]:
        """基于规则的意图识别（降级方案）"""
        results = []
        text_lower = user_input.lower()

        for scenario in self.scenarios.values():
            if not scenario.enabled:
                continue

            # 检查关键词匹配
            matched_keywords = sum(
                1 for keyword in scenario.keywords
                if keyword.lower() in text_lower
            )

            if matched_keywords > 0:
                # 简单的置信度计算
                confidence = min(0.7 + matched_keywords * 0.1, 0.95)
                results.append(IntentRecognitionResult(
                    scenario_id=scenario.scenario_id,
                    confidence=confidence
                ))

        logger.info(f"Rule-based intent recognition: {len(results)} intents found")
        return results

    def _extract_slots(
        self,
        user_input: str,
        scenario: ScenarioSchema,
        blackboard: Blackboard,
        user_profile: UserProfile
    ) -> Dict[str, SlotExtractionResult]:
        """槽位提取"""
        slots = {}

        # 构建上下文
        context = self._build_context(blackboard)

        # 构建槽位定义
        slot_definitions = [
            {
                "name": slot.name,
                "type": slot.type,
                "required": slot.required,
                "description": f"{slot.name} ({slot.type})"
            }
            for slot in scenario.slots
        ]

        # 调用LLM提取槽位
        result = self.llm_client.extract_slots(
            user_input,
            context,
            slot_definitions
        )

        if result and "slots" in result:
            for slot_name, value in result["slots"].items():
                slots[slot_name] = SlotExtractionResult(
                    slot_name=slot_name,
                    value=value,
                    source=SlotSource.USER_INPUT,
                    confidence=0.85,
                    original_text=user_input
                )

        # Level 2: 从会话上下文补全
        for slot_def in scenario.slots:
            if slot_def.name in slots:
                continue

            if "context_history" in slot_def.extraction_source:
                entity = blackboard.get_entity(slot_def.name)
                if entity:
                    slots[slot_def.name] = SlotExtractionResult(
                        slot_name=slot_def.name,
                        value=entity.value,
                        source=SlotSource.CONTEXT_HISTORY,
                        confidence=entity.confidence
                    )

        # Level 3: 从用户画像补全
        for slot_def in scenario.slots:
            if slot_def.name in slots:
                continue

            if "user_profile" in slot_def.extraction_source:
                value = self._extract_from_profile(slot_def.name, user_profile)
                if value is not None:
                    slots[slot_def.name] = SlotExtractionResult(
                        slot_name=slot_def.name,
                        value=value,
                        source=SlotSource.USER_PROFILE,
                        confidence=0.75
                    )

        return slots

    def _extract_from_profile(self, slot_name: str, profile: UserProfile) -> Optional[Any]:
        """从用户画像中提取槽位值"""
        # 根据槽位名称从画像中提取
        if slot_name == "platform" and profile.preferences.default_platforms:
            return profile.preferences.default_platforms
        elif slot_name == "price_range" and profile.preferences.price_range:
            return {
                "min": profile.preferences.price_range.min,
                "max": profile.preferences.price_range.max
            }
        elif slot_name == "favorite_brands" and profile.preferences.favorite_brands:
            return profile.preferences.favorite_brands

        return None

    def _build_context(self, blackboard: Blackboard) -> str:
        """构建上下文字符串"""
        parts = []

        # 历史对话
        if blackboard.history:
            recent_history = blackboard.history[-3:]
            history_str = "\n".join([
                f"轮次{h.turn}: {h.user_input}"
                for h in recent_history
            ])
            parts.append(f"历史对话:\n{history_str}")

        # 上下文实体
        if blackboard.context.entities:
            entities_str = ", ".join([
                f"{key}={entity.value}"
                for key, entity in blackboard.context.entities.items()
            ])
            parts.append(f"上下文实体: {entities_str}")

        return "\n\n".join(parts) if parts else "无上下文"
