"""
LLM客户端 - 用于大模型调用
"""
import logging
import json
from typing import Optional, List, Dict, Any
from openai import OpenAI
from openai.types.chat import ChatCompletion

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM客户端封装（OpenAI兼容接口）"""

    def __init__(
        self,
        base_url: str = "https://api.poe.com/v1",
        api_key: str = "G7VW-c1iJ-ZhDLlvDLeSp19YnKy_75Ros2_N_6ooY6w",
        model: str = "gemini-3-flash",
        timeout: int = 5
    ):
        """
        初始化LLM客户端

        Args:
            base_url: API基础URL
            api_key: API密钥
            model: 模型名称
            timeout: 超时时间（秒）
        """
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=timeout
        )
        self.model = model
        self.timeout = timeout
        logger.info(f"LLM client initialized: {model}")

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        json_mode: bool = False
    ) -> Optional[str]:
        """
        调用聊天接口

        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            json_mode: 是否使用JSON模式

        Returns:
            模型响应文本
        """
        try:
            logger.info(f"[LLMClient] Calling LLM API - model={self.model}, messages_count={len(messages)}, temperature={temperature}, json_mode={json_mode}")
            logger.debug(f"[LLMClient] Last message: {messages[-1]['content'][:200]}...")

            params = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
            }

            if max_tokens:
                params["max_tokens"] = max_tokens

            if json_mode:
                params["response_format"] = {"type": "json_object"}

            response: ChatCompletion = self.client.chat.completions.create(**params)

            content = response.choices[0].message.content
            usage = response.usage
            logger.info(f"[LLMClient] LLM API call success - response_length={len(content)}, prompt_tokens={usage.prompt_tokens}, completion_tokens={usage.completion_tokens}, total_tokens={usage.total_tokens}")
            logger.debug(f"[LLMClient] Response preview: {content[:200]}...")
            return content

        except Exception as e:
            logger.error(f"[LLMClient] LLM API call failed - error={e}", exc_info=True)
            return None

    def extract_json(self, text: str) -> Optional[dict]:
        """
        从文本中提取JSON

        Args:
            text: 文本内容

        Returns:
            解析后的JSON对象
        """
        try:
            # 尝试直接解析
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取代码块中的JSON
            if "```json" in text:
                start = text.find("```json") + 7
                end = text.find("```", start)
                json_text = text[start:end].strip()
                try:
                    return json.loads(json_text)
                except json.JSONDecodeError:
                    pass

            # 尝试提取{}包裹的内容
            if "{" in text and "}" in text:
                start = text.find("{")
                end = text.rfind("}") + 1
                json_text = text[start:end]
                try:
                    return json.loads(json_text)
                except json.JSONDecodeError:
                    pass

            logger.error("Failed to extract JSON from text")
            return None

    def detect_intent(
        self,
        user_input: str,
        context: str,
        scenarios: List[str]
    ) -> Optional[Dict[str, Any]]:
        """
        意图识别

        Args:
            user_input: 用户输入
            context: 上下文信息
            scenarios: 场景列表

        Returns:
            识别结果 {"intents": [{"scenario_id": str, "confidence": float}]}
        """
        system_prompt = f"""你是一个意图识别助手。根据用户输入和上下文，识别用户的意图。

可用场景：
{chr(10).join(f"- {s}" for s in scenarios)}

请返回JSON格式：
{{
    "intents": [
        {{"scenario_id": "场景ID", "confidence": 0.95}}
    ]
}}

如果无法匹配任何场景，返回空列表。"""

        user_prompt = f"""上下文：{context}

用户输入：{user_input}

请识别意图。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = self.chat(messages, temperature=0.3, json_mode=True)
        if response:
            return self.extract_json(response)
        return None

    def extract_slots(
        self,
        user_input: str,
        context: str,
        slot_definitions: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """
        槽位提取

        Args:
            user_input: 用户输入
            context: 上下文信息
            slot_definitions: 槽位定义列表

        Returns:
            提取结果 {"slots": {"slot_name": "value"}}
        """
        system_prompt = f"""你是一个槽位提取助手。从用户输入和上下文中提取指定的槽位值。

槽位定义：
{json.dumps(slot_definitions, ensure_ascii=False, indent=2)}

请返回JSON格式：
{{
    "slots": {{
        "slot_name": "提取的值"
    }}
}}

如果某个槽位无法提取，则不要包含该槽位。"""

        user_prompt = f"""上下文：{context}

用户输入：{user_input}

请提取槽位。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = self.chat(messages, temperature=0.3, json_mode=True)
        if response:
            return self.extract_json(response)
        return None

    def detect_speech_act(
        self,
        user_input: str,
        context: str,
        has_pending_clarification: bool
    ) -> Optional[str]:
        """
        Speech Act判断

        Args:
            user_input: 用户输入
            context: 上下文信息
            has_pending_clarification: 是否有待确认的澄清

        Returns:
            Speech Act类型: request / correction / confirmation / cancellation / chit_chat
        """
        system_prompt = """你是一个Speech Act判断助手。判断用户输入的行为类型。

可能的类型：
- request: 正常请求
- correction: 修正上一轮结果（如："不是"、"我说的是"）
- confirmation: 确认系统追问（如："对"、"是的"、"没错"）
- cancellation: 取消当前请求（如："算了"、"不查了"）
- chit_chat: 闲聊

请返回JSON格式：
{
    "speech_act": "类型"
}"""

        pending_info = "系统有一个待确认的问题。" if has_pending_clarification else "没有待确认的问题。"

        user_prompt = f"""上下文：{context}

{pending_info}

用户输入：{user_input}

请判断Speech Act。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        response = self.chat(messages, temperature=0.2, json_mode=True)
        if response:
            result = self.extract_json(response)
            return result.get("speech_act") if result else None
        return None
