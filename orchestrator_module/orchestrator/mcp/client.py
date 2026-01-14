"""MCP 客户端

与 MCP 服务器通信，调用工具
注意:当前为 Mock 实现，用于 MVP 测试
"""
from typing import Any, Dict, Optional, Callable
from dataclasses import dataclass


@dataclass
class MCPToolInfo:
    """MCP 工具信息"""
    name: str
    description: str
    parameters: Dict[str, Any]


class MCPClient:
    """MCP 客户端

    当前为 Mock 实现，用于 MVP 开发和测试
    未来将集成真实的 MCP SDK
    """

    def __init__(self):
        self._tools: Dict[str, MCPToolInfo] = {}
        self._mock_handlers: Dict[str, Callable] = {}

    def register_mock_tool(
        self,
        tool_id: str,
        tool_info: MCPToolInfo,
        mock_result: Any = None,
        mock_handler: Optional[Callable] = None
    ):
        """注册 Mock 工具（仅用于测试）

        Args:
            tool_id: 工具标识符（格式: server/tool-name）
            tool_info: 工具信息
            mock_result: Mock 返回结果（如果未提供 handler）
            mock_handler: Mock 处理函数
        """
        self._tools[tool_id] = tool_info

        if mock_handler:
            self._mock_handlers[tool_id] = mock_handler
        elif mock_result is not None:
            self._mock_handlers[tool_id] = lambda params: mock_result
        else:
            self._mock_handlers[tool_id] = lambda params: {"success": True}

    async def call_tool(self, tool_id: str, params: Dict[str, Any]) -> Any:
        """调用 MCP 工具

        Args:
            tool_id: 工具标识符
            params: 工具参数

        Returns:
            工具执行结果

        Raises:
            ValueError: 工具不存在
        """
        if tool_id not in self._tools:
            raise ValueError(f"Tool not found: {tool_id}")

        handler = self._mock_handlers.get(tool_id)
        if handler:
            return handler(params)

        return {"success": True}

    def list_tools(self) -> Dict[str, MCPToolInfo]:
        """列出所有已注册的工具

        Returns:
            工具字典 {tool_id: MCPToolInfo}
        """
        return self._tools.copy()

    def get_tool_info(self, tool_id: str) -> MCPToolInfo:
        """获取工具信息

        Args:
            tool_id: 工具标识符

        Returns:
            工具信息

        Raises:
            ValueError: 工具不存在
        """
        if tool_id not in self._tools:
            raise ValueError(f"Tool not found: {tool_id}")

        return self._tools[tool_id]
