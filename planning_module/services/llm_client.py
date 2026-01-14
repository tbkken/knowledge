"""
LLM客户端封装（OpenAI兼容接口）
"""
import logging
import json
from typing import List, Dict, Optional, Any
from openai import OpenAI
from openai.types.chat import ChatCompletion

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM客户端封装"""

    def __init__(
        self,
        base_url: str = "https://api.poe.com/v1",
        api_key: str = "",
        model: str = "gemini-3-pro",
        timeout: int = 10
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
        logger.info(f"[LLMClient] LLM client initialized: model={model}")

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
            logger.info(f"[LLMClient] Calling LLM API - model={self.model}, messages_count={len(messages)}, temperature={temperature}")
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
            logger.info(f"[LLMClient] LLM API call success - response_length={len(content)}, prompt_tokens={usage.prompt_tokens}, completion_tokens={usage.completion_tokens}")
            logger.debug(f"[LLMClient] Response preview: {content[:200]}...")
            return content

        except Exception as e:
            logger.error(f"[LLMClient] LLM API call failed - error={e}", exc_info=True)
            return None

    def extract_json(self, text: str) -> Optional[Dict[str, Any]]:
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
            pass

        # 尝试提取代码块中的JSON
        if "```json" in text:
            try:
                start = text.find("```json") + 7
                end = text.find("```", start)
                json_text = text[start:end].strip()
                return json.loads(json_text)
            except (json.JSONDecodeError, ValueError):
                pass

        # 尝试提取```包裹的内容
        if "```" in text:
            try:
                start = text.find("```") + 3
                # 跳过可能的语言标识
                if text[start:start+10].strip().isalpha():
                    start = text.find("\n", start) + 1
                end = text.find("```", start)
                json_text = text[start:end].strip()
                return json.loads(json_text)
            except (json.JSONDecodeError, ValueError):
                pass

        # 尝试提取{}包裹的内容
        if "{" in text and "}" in text:
            try:
                start = text.find("{")
                end = text.rfind("}") + 1
                json_text = text[start:end]
                return json.loads(json_text)
            except json.JSONDecodeError:
                pass

        logger.error("[LLMClient] Failed to extract JSON from text")
        return None

    def generate_tool_query(
        self,
        scenario_name: str,
        scenario_description: str,
        slot_names: List[str]
    ) -> str:
        """
        生成工具检索查询

        Args:
            scenario_name: 场景名称
            scenario_description: 场景描述
            slot_names: 槽位名称列表

        Returns:
            查询文本
        """
        query = f"{scenario_name}"
        if scenario_description:
            query += f" {scenario_description}"
        if slot_names:
            query += f" 参数: {', '.join(slot_names)}"
        return query
