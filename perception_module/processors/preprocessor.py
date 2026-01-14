"""
输入预处理模块
"""
import re
import logging
from typing import Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import threading

logger = logging.getLogger(__name__)


class SecurityChecker:
    """安全检查器"""

    # 敏感词列表（示例）
    SENSITIVE_WORDS = [
        "fuck", "shit", "damn",
        "傻逼", "操", "妈的"
    ]

    # SQL注入特征
    SQL_INJECTION_PATTERNS = [
        r"(\bOR\b|\bAND\b).+?=.+?",
        r";\s*(DROP|DELETE|UPDATE|INSERT)",
        r"--",
        r"/\*.*?\*/",
        r"UNION\s+SELECT",
    ]

    # XSS攻击特征
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"onerror\s*=",
        r"onload\s*=",
    ]

    # Prompt注入特征
    PROMPT_INJECTION_PATTERNS = [
        r"ignore\s+(previous|above|all)\s+(instructions?|prompts?)",
        r"you\s+are\s+now",
        r"system\s*:\s*",
        r"<\|im_start\|>",
        r"<\|im_end\|>",
    ]

    MAX_LENGTH = 2000

    @classmethod
    def check_length(cls, text: str) -> Tuple[bool, Optional[str]]:
        """检查输入长度"""
        if len(text) > cls.MAX_LENGTH:
            return False, f"输入文本超过长度限制（{cls.MAX_LENGTH}字符）"
        return True, None

    @classmethod
    def check_sensitive_words(cls, text: str) -> Tuple[bool, Optional[str]]:
        """检测敏感词"""
        text_lower = text.lower()
        for word in cls.SENSITIVE_WORDS:
            if word.lower() in text_lower:
                return False, f"检测到敏感内容"
        return True, None

    @classmethod
    def check_sql_injection(cls, text: str) -> Tuple[bool, Optional[str]]:
        """检测SQL注入"""
        for pattern in cls.SQL_INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return False, "检测到SQL注入特征"
        return True, None

    @classmethod
    def check_xss(cls, text: str) -> Tuple[bool, Optional[str]]:
        """检测XSS攻击"""
        for pattern in cls.XSS_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return False, "检测到XSS攻击特征"
        return True, None

    @classmethod
    def check_prompt_injection(cls, text: str) -> Tuple[bool, Optional[str]]:
        """检测Prompt注入"""
        for pattern in cls.PROMPT_INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return False, "检测到Prompt注入特征"
        return True, None

    @classmethod
    def check(cls, text: str) -> Tuple[bool, Optional[str]]:
        """执行所有安全检查"""
        checks = [
            cls.check_length,
            cls.check_sensitive_words,
            cls.check_sql_injection,
            cls.check_xss,
            cls.check_prompt_injection,
        ]

        for check_func in checks:
            passed, error_msg = check_func(text)
            if not passed:
                logger.warning(f"Security check failed: {error_msg}")
                return False, error_msg

        return True, None


class TextNormalizer:
    """文本标准化器"""

    # 全角转半角映射
    FULLWIDTH_TO_HALFWIDTH = str.maketrans(
        "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ０１２３４５６７８９",
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    )

    @staticmethod
    def remove_extra_spaces(text: str) -> str:
        """去除多余空格"""
        # 将多个连续空格替换为单个空格
        text = re.sub(r'\s+', ' ', text)
        return text

    @staticmethod
    def strip_whitespace(text: str) -> str:
        """去除首尾空白"""
        return text.strip()

    @staticmethod
    def fullwidth_to_halfwidth(text: str) -> str:
        """全角转半角"""
        return text.translate(TextNormalizer.FULLWIDTH_TO_HALFWIDTH)

    @staticmethod
    def traditional_to_simplified(text: str) -> str:
        """繁体转简体（简化版，实际应使用opencc库）"""
        # 这里只是示例，实际应该使用专业的转换库
        mapping = {
            "華為": "华为",
            "機": "机",
            "電": "电",
            "話": "话",
        }
        for trad, simp in mapping.items():
            text = text.replace(trad, simp)
        return text

    @classmethod
    def normalize(cls, text: str, convert_traditional: bool = True) -> str:
        """执行所有标准化处理"""
        text = cls.strip_whitespace(text)
        text = cls.remove_extra_spaces(text)
        text = cls.fullwidth_to_halfwidth(text)

        if convert_traditional:
            text = cls.traditional_to_simplified(text)

        logger.debug(f"Text normalized: {text}")
        return text


class RateLimiter:
    """速率限制器"""

    def __init__(self):
        self.user_requests = defaultdict(list)  # user_id -> [timestamp, ...]
        self.session_requests = defaultdict(list)  # session_id -> [timestamp, ...]
        self.lock = threading.Lock()

        # 限制配置
        self.USER_LIMIT_PER_MINUTE = 20
        self.SESSION_LIMIT_PER_SECOND = 2
        self.BURST_ALLOWANCE = 5

    def _clean_old_requests(self, requests: list, window: timedelta):
        """清理过期的请求记录"""
        now = datetime.now()
        cutoff = now - window
        return [ts for ts in requests if ts > cutoff]

    def check_user_limit(self, user_id: str, rate_multiplier: float = 1.0) -> Tuple[bool, Optional[str]]:
        """检查用户级别限流"""
        with self.lock:
            now = datetime.now()
            window = timedelta(minutes=1)

            # 清理过期记录
            self.user_requests[user_id] = self._clean_old_requests(
                self.user_requests[user_id],
                window
            )

            # 计算实际限制
            limit = int(self.USER_LIMIT_PER_MINUTE * rate_multiplier)
            current_count = len(self.user_requests[user_id])

            if current_count >= limit:
                return False, f"用户请求过于频繁，请稍后重试"

            # 记录本次请求
            self.user_requests[user_id].append(now)
            return True, None

    def check_session_limit(self, session_id: str) -> Tuple[bool, Optional[str]]:
        """检查会话级别限流"""
        with self.lock:
            now = datetime.now()
            window = timedelta(seconds=1)

            # 清理过期记录
            self.session_requests[session_id] = self._clean_old_requests(
                self.session_requests[session_id],
                window
            )

            current_count = len(self.session_requests[session_id])

            if current_count >= self.SESSION_LIMIT_PER_SECOND:
                return False, f"会话请求过于频繁，请稍后重试"

            # 记录本次请求
            self.session_requests[session_id].append(now)
            return True, None

    def check(
        self,
        user_id: str,
        session_id: str,
        rate_multiplier: float = 1.0
    ) -> Tuple[bool, Optional[str]]:
        """执行速率限制检查"""
        # 检查用户级别限流
        passed, error_msg = self.check_user_limit(user_id, rate_multiplier)
        if not passed:
            logger.warning(f"Rate limit exceeded for user: {user_id}")
            return False, error_msg

        # 检查会话级别限流
        passed, error_msg = self.check_session_limit(session_id)
        if not passed:
            logger.warning(f"Rate limit exceeded for session: {session_id}")
            return False, error_msg

        return True, None


class InputPreprocessor:
    """输入预处理器"""

    def __init__(self):
        self.security_checker = SecurityChecker()
        self.text_normalizer = TextNormalizer()
        self.rate_limiter = RateLimiter()

    def process(
        self,
        text: str,
        user_id: str,
        session_id: str,
        rate_multiplier: float = 1.0
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        处理输入

        Args:
            text: 原始输入文本
            user_id: 用户ID
            session_id: 会话ID
            rate_multiplier: 限流倍率

        Returns:
            (是否通过, 标准化后的文本, 错误信息)
        """
        logger.info(f"[Preprocessor] Start processing input - user_id={user_id}, session_id={session_id}, text_length={len(text)}")
        logger.debug(f"[Preprocessor] Original text: {text[:100]}...")

        # 1. 速率限制检查
        logger.debug(f"[Preprocessor] Step 1: Rate limit check")
        passed, error_msg = self.rate_limiter.check(user_id, session_id, rate_multiplier)
        if not passed:
            logger.warning(f"[Preprocessor] Rate limit check failed - user_id={user_id}, session_id={session_id}, error={error_msg}")
            return False, None, error_msg
        logger.debug(f"[Preprocessor] Rate limit check passed")

        # 2. 安全检查
        logger.debug(f"[Preprocessor] Step 2: Security check")
        passed, error_msg = self.security_checker.check(text)
        if not passed:
            logger.warning(f"[Preprocessor] Security check failed - user_id={user_id}, error={error_msg}")
            return False, None, error_msg
        logger.debug(f"[Preprocessor] Security check passed")

        # 3. 文本标准化
        logger.debug(f"[Preprocessor] Step 3: Text normalization")
        normalized_text = self.text_normalizer.normalize(text)
        logger.info(f"[Preprocessor] Processing completed successfully - normalized_length={len(normalized_text)}")
        logger.debug(f"[Preprocessor] Normalized text: {normalized_text[:100]}...")

        return True, normalized_text, None
