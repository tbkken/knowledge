import pytest
from orchestrator.core.tool_registry import ToolRegistry
from orchestrator.mcp.client import MCPClient, MCPToolInfo


def test_register_tools_from_client():
    """测试从 MCP 客户端注册工具"""
    client = MCPClient()
    client.register_mock_tool(
        "database/export",
        MCPToolInfo(
            name="export",
            description="Export database",
            parameters={"db": {"type": "string"}}
        )
    )
    client.register_mock_tool(
        "filesystem/compress",
        MCPToolInfo(
            name="compress",
            description="Compress file",
            parameters={"file": {"type": "string"}}
        )
    )

    registry = ToolRegistry(client)
    registry.refresh()

    tools = registry.list_tools()
    assert len(tools) == 2
    assert "database/export" in tools


def test_filter_tools_by_patterns():
    """测试按模式过滤工具"""
    client = MCPClient()
    client.register_mock_tool("database/export", MCPToolInfo("export", "", {}))
    client.register_mock_tool("database/import", MCPToolInfo("import", "", {}))
    client.register_mock_tool("filesystem/compress", MCPToolInfo("compress", "", {}))

    registry = ToolRegistry(client)
    registry.refresh()

    # 测试通配符
    filtered = registry.filter_tools(["database/*"])
    assert len(filtered) == 2
    assert "database/export" in filtered
    assert "database/import" in filtered

    # 测试精确匹配
    filtered = registry.filter_tools(["filesystem/compress"])
    assert len(filtered) == 1
    assert "filesystem/compress" in filtered


def test_get_tool_info():
    """测试获取工具信息"""
    client = MCPClient()
    tool_info = MCPToolInfo(
        name="export",
        description="Export data",
        parameters={"db": {"type": "string"}}
    )
    client.register_mock_tool("database/export", tool_info)

    registry = ToolRegistry(client)
    registry.refresh()

    info = registry.get_tool_info("database/export")
    assert info.name == "export"
    assert info.description == "Export data"


def test_tool_exists():
    """测试检查工具是否存在"""
    client = MCPClient()
    client.register_mock_tool("test/tool", MCPToolInfo("tool", "", {}))

    registry = ToolRegistry(client)
    registry.refresh()

    assert registry.tool_exists("test/tool") is True
    assert registry.tool_exists("nonexistent/tool") is False
