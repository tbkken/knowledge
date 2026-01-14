import pytest
from orchestrator.mcp.client import MCPClient, MCPToolInfo


@pytest.mark.asyncio
async def test_call_tool_success():
    """测试成功调用工具"""
    client = MCPClient()

    # 注册 mock 工具
    client.register_mock_tool(
        "test/echo",
        MCPToolInfo(
            name="echo",
            description="Echo input",
            parameters={"input": {"type": "string"}}
        ),
        mock_result={"output": "echoed"}
    )

    result = await client.call_tool("test/echo", {"input": "hello"})
    assert result["output"] == "echoed"


@pytest.mark.asyncio
async def test_call_nonexistent_tool():
    """测试调用不存在的工具"""
    client = MCPClient()

    with pytest.raises(ValueError, match="Tool not found"):
        await client.call_tool("nonexistent/tool", {})


@pytest.mark.asyncio
async def test_list_tools():
    """测试列出所有工具"""
    client = MCPClient()

    client.register_mock_tool(
        "server1/tool1",
        MCPToolInfo(name="tool1", description="Tool 1", parameters={})
    )
    client.register_mock_tool(
        "server1/tool2",
        MCPToolInfo(name="tool2", description="Tool 2", parameters={})
    )

    tools = client.list_tools()
    assert len(tools) == 2
    assert "server1/tool1" in tools
    assert "server1/tool2" in tools


def test_get_tool_info():
    """测试获取工具信息"""
    client = MCPClient()

    tool_info = MCPToolInfo(
        name="test-tool",
        description="Test tool",
        parameters={"param1": {"type": "string"}}
    )
    client.register_mock_tool("server/test-tool", tool_info)

    info = client.get_tool_info("server/test-tool")
    assert info.name == "test-tool"
    assert info.description == "Test tool"
