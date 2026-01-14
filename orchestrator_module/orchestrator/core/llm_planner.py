"""LLM 编排器

使用大模型生成执行计划
"""
import json
import re
from typing import Dict, Tuple, Optional
import anthropic
from orchestrator.core.models import SkillConfig, ExecutionPlan
from orchestrator.mcp.client import MCPToolInfo
from orchestrator.utils.config import Config


class LLMPlanner:
    """LLM 编排器"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None, base_url: Optional[str] = None):
        """初始化

        Args:
            api_key: Anthropic API Key，为 None 则从环境变量读取
            model: 模型名称，为 None 则使用默认配置
        """
        self.api_key = api_key or Config.get_anthropic_api_key()
        self.model = model or Config.get_llm_model()
        self.base_url = base_url or Config.get_anthropic_base_url()

        if self.api_key:
            self.client = anthropic.Anthropic(
                api_key=self.api_key, 
                base_url=self.base_url
            )
        else:
            self.client = None

    def generate_plan(
        self,
        skill: SkillConfig,
        available_tools: Dict[str, MCPToolInfo],
        user_request: str
    ) -> ExecutionPlan:
        """生成执行计划

        Args:
            skill: Skill 配置
            available_tools: 可用工具列表
            user_request: 用户需求描述

        Returns:
            执行计划

        Raises:
            ValueError: API Key 未配置
        """
        if not self.client:
            raise ValueError("ANTHROPIC_API_KEY not configured")

        # 构建 Prompt
        system_prompt, user_prompt = self._build_prompt(
            skill, available_tools, user_request
        )

        # 调用 Claude API
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        # 解析响应
        plan_json = response.content[0].text
        plan_json = self._extract_json(plan_json)
        plan_dict = json.loads(plan_json)

        # 验证并返回
        return ExecutionPlan(**plan_dict)

    def _build_prompt(
        self,
        skill: SkillConfig,
        available_tools: Dict[str, MCPToolInfo],
        user_request: str
    ) -> Tuple[str, str]:
        """构建 Prompt

        Args:
            skill: Skill 配置
            available_tools: 可用工具
            user_request: 用户需求

        Returns:
            (system_prompt, user_prompt)
        """
        # 格式化工具列表
        tools_json = json.dumps(
            {
                tool_id: {
                    "name": info.name,
                    "description": info.description,
                    "parameters": info.parameters
                }
                for tool_id, info in available_tools.items()
            },
            indent=2,
            ensure_ascii=False
        )

        system_prompt = f"""你是一个任务编排专家。

# 你的能力域
{skill.metadata.description}

# 可用工具
{tools_json}

# 编排规则
1. 分析用户需求，分解成具体步骤
2. 只使用提供的工具列表中的工具
3. 考虑步骤间的数据依赖关系
4. 根据工具特性决定错误处理策略
5. 输出结构化的执行计划（JSON格式）

# 执行计划格式
{{
  "steps": [
    {{
      "name": "步骤描述",
      "tool": "工具名称",
      "params": {{参数字典}},
      "output": "保存到上下文的变量名（可选）",
      "on_error": "stop|continue|retry",
      "retry_count": 3,
      "retry_delay": 5,
      "reasoning": "为什么需要这一步（可选）"
    }}
  ]
}}

# 编排指导
{skill.orchestration_guidelines}

请直接输出 JSON，不要包含其他文本。
"""

        user_prompt = f"用户需求：{user_request}"

        return system_prompt, user_prompt

    def _extract_json(self, text: str) -> str:
        """从文本中提取 JSON 内容

        处理 LLM 返回的文本可能包含 markdown 代码块的情况

        Args:
            text: 原始文本

        Returns:
            清理后的 JSON 字符串
        """
        text = text.strip()

        # 尝试匹配 ```json ... ``` 或 ``` ... ``` 代码块
        pattern = r'```(?:json)?\s*([\s\S]*?)\s*```'
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip()

        # 如果没有代码块，尝试找到第一个 { 和最后一个 } 之间的内容
        first_brace = text.find('{')
        last_brace = text.rfind('}')
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            return text[first_brace:last_brace + 1]

        # 都没匹配到，返回原文本让 json.loads 报出更明确的错误
        return text
