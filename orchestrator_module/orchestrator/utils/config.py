"""配置管理"""
import os
from typing import Optional


class Config:
    """全局配置"""

    @staticmethod
    def get_anthropic_api_key() -> Optional[str]:
        """获取 Anthropic API Key

        Returns:
            API Key 或 None
        """
        return os.getenv("ANTHROPIC_API_KEY", "G7VW-c1iJ-ZhDLlvDLeSp19YnKy_75Ros2_N_6ooY6w")

    @staticmethod
    def get_llm_model() -> str:
        """获取 LLM 模型名称

        Returns:
            模型名称
        """
        return os.getenv("ORCHESTRATOR_LLM_MODEL", "claude-sonnet-4")
    
    @staticmethod
    def get_anthropic_base_url() -> str:
        """获取 Anthropic API 基础 URL

        Returns:
            基础 URL
        """
        return os.getenv("ANTHROPIC_BASE_URL", "https://api.poe.com")