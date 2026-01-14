"""
上下文装载模块
"""
import logging
from datetime import datetime
from typing import Optional, Tuple
from ..models import Blackboard, UserProfile, SpeechAct
from ..services import RedisClient, MySQLClient, LLMClient

logger = logging.getLogger(__name__)


class ContextLoader:
    """上下文装载器"""

    def __init__(
        self,
        redis_client: RedisClient,
        mysql_client: MySQLClient,
        llm_client: LLMClient
    ):
        self.redis_client = redis_client
        self.mysql_client = mysql_client
        self.llm_client = llm_client

    def load_blackboard(
        self,
        session_id: str,
        user_id: str
    ) -> Blackboard:
        """
        加载或创建Blackboard

        Args:
            session_id: 会话ID
            user_id: 用户ID

        Returns:
            Blackboard对象
        """
        logger.info(f"[ContextLoader] Loading blackboard - session_id={session_id}, user_id={user_id}")

        # 尝试从Redis加载
        blackboard = self.redis_client.load_blackboard(session_id)

        if blackboard:
            logger.info(f"[ContextLoader] Blackboard loaded from Redis - session_id={session_id}, history_turns={len(blackboard.history)}, entities_count={len(blackboard.context.entities)}")
            # 延长TTL
            self.redis_client.extend_ttl(session_id)
            logger.debug(f"[ContextLoader] TTL extended for session: {session_id}")
        else:
            # 创建新会话
            logger.info(f"[ContextLoader] Creating new blackboard - session_id={session_id}, user_id={user_id}")
            blackboard = Blackboard(
                session_id=session_id,
                user_id=user_id
            )
            # 保存到Redis
            self.redis_client.save_blackboard(blackboard)
            logger.info(f"[ContextLoader] New blackboard created and saved - session_id={session_id}")

        return blackboard

    def load_user_profile(self, user_id: str) -> UserProfile:
        """
        加载用户画像

        Args:
            user_id: 用户ID

        Returns:
            UserProfile对象
        """
        logger.info(f"[ContextLoader] Loading user profile - user_id={user_id}")
        profile = self.mysql_client.load_user_profile(user_id)
        logger.info(f"[ContextLoader] User profile loaded - user_id={user_id}, vip_level={profile.vip_level}, location={profile.demographics.location if profile.demographics else 'N/A'}")
        logger.debug(f"[ContextLoader] User preferences: platforms={profile.preferences.default_platforms}, brands={profile.preferences.favorite_brands}")
        return profile

    def detect_speech_act(
        self,
        user_input: str,
        blackboard: Blackboard
    ) -> SpeechAct:
        """
        判断Speech Act

        Args:
            user_input: 用户输入
            blackboard: 会话状态

        Returns:
            SpeechAct类型
        """
        logger.info(f"[ContextLoader] Detecting speech act - input_length={len(user_input)}")
        logger.debug(f"[ContextLoader] User input: {user_input[:100]}...")

        # 1. 检查是否有待确认的澄清
        has_pending_clarification = blackboard.context.pending_clarification is not None
        logger.debug(f"[ContextLoader] Has pending clarification: {has_pending_clarification}")

        # 2. 如果有待确认的澄清，优先检测确认性表达
        if has_pending_clarification:
            if self._is_confirmation(user_input):
                logger.info(f"[ContextLoader] Speech act detected: CONFIRMATION (rule-based)")
                return SpeechAct.CONFIRMATION
            elif self._is_correction(user_input):
                logger.info(f"[ContextLoader] Speech act detected: CORRECTION (rule-based)")
                return SpeechAct.CORRECTION

        # 3. 检测取消意图
        if self._is_cancellation(user_input):
            logger.info(f"[ContextLoader] Speech act detected: CANCELLATION (rule-based)")
            return SpeechAct.CANCELLATION

        # 4. 检测修正意图
        if self._is_correction(user_input):
            logger.info(f"[ContextLoader] Speech act detected: CORRECTION (rule-based)")
            return SpeechAct.CORRECTION

        # 5. 使用LLM判断
        logger.debug(f"[ContextLoader] Using LLM for speech act detection")
        context = self._build_context_summary(blackboard)
        logger.debug(f"[ContextLoader] Context summary length: {len(context)}")

        speech_act_str = self.llm_client.detect_speech_act(
            user_input,
            context,
            has_pending_clarification
        )
        logger.debug(f"[ContextLoader] LLM returned speech act: {speech_act_str}")

        if speech_act_str:
            try:
                speech_act = SpeechAct(speech_act_str)
                logger.info(f"[ContextLoader] Speech act detected: {speech_act.value} (LLM-based)")
                return speech_act
            except ValueError:
                logger.warning(f"[ContextLoader] Invalid speech act from LLM: {speech_act_str}, using default")

        # 6. 默认为正常请求
        logger.info(f"[ContextLoader] Speech act detected: REQUEST (default)")
        return SpeechAct.REQUEST

    def _is_confirmation(self, text: str) -> bool:
        """检测确认性表达"""
        confirmation_keywords = [
            "对", "是的", "没错", "是", "对的", "嗯", "好的",
            "yes", "yeah", "yep", "ok", "okay"
        ]
        text_lower = text.lower().strip()
        return any(keyword in text_lower for keyword in confirmation_keywords)

    def _is_correction(self, text: str) -> bool:
        """检测修正意图"""
        correction_keywords = [
            "不是", "不对", "我说的是", "不", "错了", "应该是",
            "no", "not", "wrong"
        ]
        text_lower = text.lower().strip()
        return any(keyword in text_lower for keyword in correction_keywords)

    def _is_cancellation(self, text: str) -> bool:
        """检测取消意图"""
        cancellation_keywords = [
            "算了", "不查了", "不用了", "取消", "退出",
            "cancel", "quit", "exit", "stop"
        ]
        text_lower = text.lower().strip()
        return any(keyword in text_lower for keyword in cancellation_keywords)

    def _build_context_summary(self, blackboard: Blackboard) -> str:
        """构建上下文摘要"""
        parts = []

        # 历史对话
        if blackboard.history:
            recent_history = blackboard.history[-3:]  # 最近3轮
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

        # 活跃场景
        if blackboard.context.active_scenarios:
            scenarios_str = ", ".join(blackboard.context.active_scenarios)
            parts.append(f"活跃场景: {scenarios_str}")

        return "\n\n".join(parts) if parts else "无上下文"

    def save_blackboard(self, blackboard: Blackboard) -> bool:
        """保存Blackboard"""
        return self.redis_client.save_blackboard(blackboard)
