"""端到端集成测试"""
import pytest
from orchestrator.core.skill_loader import SkillLoader
from orchestrator.core.tool_registry import ToolRegistry
from orchestrator.core.llm_planner import LLMPlanner
from orchestrator.core.executor import ExecutionEngine
from orchestrator.mcp.client import MCPClient, MCPToolInfo


@pytest.mark.asyncio
@pytest.mark.integration
async def test_full_workflow_mock():
    """测试完整工作流（使用 Mock 工具）"""
    # 1. 加载 Skill
    loader = SkillLoader()
    skill = loader.load_skill("example-skill")

    assert skill.metadata.name == "test-skill"

    # 2. 设置 Mock MCP 工具
    client = MCPClient()
    client.register_mock_tool(
        "test-server/tool1",
        MCPToolInfo("tool1", "Test tool 1", {"param": {"type": "string"}}),
        mock_result={"output": "result1"}
    )
    client.register_mock_tool(
        "test-server/tool2",
        MCPToolInfo("tool2", "Test tool 2", {"input": {"type": "string"}}),
        mock_result={"output": "result2"}
    )

    # 3. 工具注册
    registry = ToolRegistry(client)
    registry.refresh()

    # 4. 过滤工具
    available_tools = registry.filter_tools(skill.tools)
    assert len(available_tools) == 2

    # 5. Mock LLM 编排（跳过真实 API 调用）
    # 直接创建执行计划
    from orchestrator.core.models import ExecutionPlan, ExecutionStep

    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="test-server/tool1",
                params={"param": "value"},
                output="result1",
                on_error="stop"
            ),
            ExecutionStep(
                name="步骤2",
                tool="test-server/tool2",
                params={"input": "${context.result1.output}"},
                on_error="stop"
            )
        ]
    )

    # 6. 执行
    engine = ExecutionEngine(client)
    context = await engine.execute(plan)

    # 7. 验证
    assert context.get("result1")["output"] == "result1"


def test_skill_loader_integration():
    """测试 Skill 加载器集成"""
    loader = SkillLoader()

    # 列出所有 skills
    skills = loader.list_skills()
    assert "example-skill" in skills or "file-processing" in skills

    # 加载一个 skill
    if "file-processing" in skills:
        skill = loader.load_skill("file-processing")
        assert skill.metadata.name == "file-processing"
        assert len(skill.tools) > 0
