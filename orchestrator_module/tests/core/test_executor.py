import pytest
from orchestrator.core.executor import ExecutionEngine
from orchestrator.core.models import ExecutionPlan, ExecutionStep
from orchestrator.core.context import ExecutionContext
from orchestrator.mcp.client import MCPClient, MCPToolInfo


@pytest.mark.asyncio
async def test_execute_simple_plan():
    """测试执行简单计划"""
    # 准备 MCP 客户端
    client = MCPClient()
    client.register_mock_tool(
        "test/tool1",
        MCPToolInfo("tool1", "Test tool", {}),
        mock_result={"result": "success"}
    )

    # 准备执行计划
    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="test/tool1",
                params={},
                on_error="stop"
            )
        ]
    )

    # 执行
    engine = ExecutionEngine(client)
    context = await engine.execute(plan)

    assert isinstance(context, ExecutionContext)


@pytest.mark.asyncio
async def test_execute_with_context_variables():
    """测试上下文变量传递"""
    client = MCPClient()

    # 第一个工具返回数据
    client.register_mock_tool(
        "test/tool1",
        MCPToolInfo("tool1", "", {}),
        mock_result={"file": "/tmp/test.txt"}
    )

    # 第二个工具接收数据
    tool2_params = {}
    def tool2_handler(params):
        tool2_params.update(params)
        return {"success": True}

    client.register_mock_tool(
        "test/tool2",
        MCPToolInfo("tool2", "", {}),
        mock_handler=tool2_handler
    )

    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="test/tool1",
                params={},
                output="result1",
                on_error="stop"
            ),
            ExecutionStep(
                name="步骤2",
                tool="test/tool2",
                params={"input": "${context.result1.file}"},
                on_error="stop"
            )
        ]
    )

    engine = ExecutionEngine(client)
    context = await engine.execute(plan)

    # 验证变量传递
    assert context.get("result1")["file"] == "/tmp/test.txt"
    assert tool2_params["input"] == "/tmp/test.txt"


@pytest.mark.asyncio
async def test_execute_with_error_stop():
    """测试错误停止策略"""
    client = MCPClient()

    # 第一个工具失败
    def failing_tool(params):
        raise Exception("Tool failed")

    client.register_mock_tool(
        "test/tool1",
        MCPToolInfo("tool1", "", {}),
        mock_handler=failing_tool
    )

    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="test/tool1",
                params={},
                on_error="stop"
            )
        ]
    )

    engine = ExecutionEngine(client)

    with pytest.raises(Exception, match="Tool failed"):
        await engine.execute(plan)


@pytest.mark.asyncio
async def test_execute_with_error_continue():
    """测试错误继续策略"""
    client = MCPClient()

    # 第一个工具失败
    def failing_tool(params):
        raise Exception("Tool failed")

    client.register_mock_tool(
        "test/tool1",
        MCPToolInfo("tool1", "", {}),
        mock_handler=failing_tool
    )

    # 第二个工具成功
    client.register_mock_tool(
        "test/tool2",
        MCPToolInfo("tool2", "", {}),
        mock_result={"success": True}
    )

    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="test/tool1",
                params={},
                on_error="continue"  # 失败继续
            ),
            ExecutionStep(
                name="步骤2",
                tool="test/tool2",
                params={},
                on_error="stop"
            )
        ]
    )

    engine = ExecutionEngine(client)
    context = await engine.execute(plan)

    # 第二步应该执行成功
    assert context is not None
