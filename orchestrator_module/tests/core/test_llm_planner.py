import pytest
from unittest.mock import Mock, patch, AsyncMock
from orchestrator.core.llm_planner import LLMPlanner
from orchestrator.core.models import SkillConfig, SkillMetadata, ExecutionPlan
from orchestrator.mcp.client import MCPToolInfo


@pytest.fixture
def skill_config():
    """测试用 Skill 配置"""
    return SkillConfig(
        metadata=SkillMetadata(
            name="test-skill",
            version="1.0.0",
            author="test",
            description="Test skill"
        ),
        tools=["test/*"],
        orchestration_guidelines="Test guidelines"
    )


@pytest.fixture
def mock_tools():
    """Mock 工具信息"""
    return {
        "test/tool1": MCPToolInfo(
            name="tool1",
            description="Test tool 1",
            parameters={"param1": {"type": "string"}}
        ),
        "test/tool2": MCPToolInfo(
            name="tool2",
            description="Test tool 2",
            parameters={"param2": {"type": "number"}}
        )
    }


def test_generate_plan():
    """测试generate_plan方法的基本调用"""
    planner = LLMPlanner()

    plan = planner.generate_plan(
        skill=SkillConfig(
            metadata=SkillMetadata(name="t", version="1", author="t", description="t"),
            tools=[],
            orchestration_guidelines=""
        ),
        available_tools={},
        user_request="test"
    )
    print(plan)


def test_build_prompt(skill_config, mock_tools):
    """测试构建 Prompt"""
    with patch('anthropic.AsyncAnthropic') as mock_anthropic_class:
        mock_client = AsyncMock()
        mock_anthropic_class.return_value = mock_client

        planner = LLMPlanner()

        system_prompt, user_prompt = planner._build_prompt(
            skill=skill_config,
            available_tools=mock_tools,
            user_request="执行测试"
        )

        assert "任务编排专家" in system_prompt
        assert "Test guidelines" in system_prompt
        assert "test/tool1" in system_prompt
        assert "执行测试" in user_prompt
