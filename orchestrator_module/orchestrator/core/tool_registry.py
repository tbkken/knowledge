"""工具注册中心

管理和发现可用的 MCP 工具
"""
import fnmatch
from typing import Dict, List
from orchestrator.mcp.client import MCPClient, MCPToolInfo


class ToolRegistry:
    """工具注册中心"""

    def __init__(self, mcp_client: MCPClient):
        """初始化

        Args:
            mcp_client: MCP 客户端实例
        """
        self.mcp_client = mcp_client
        self._tools: Dict[str, MCPToolInfo] = {}

    def refresh(self):
        """刷新工具列表

        从 MCP 客户端获取最新的工具列表
        """
        self._tools = self.mcp_client.list_tools()

    def list_tools(self) -> Dict[str, MCPToolInfo]:
        """列出所有工具

        Returns:
            工具字典 {tool_id: MCPToolInfo}
        """
        return self._tools.copy()

    def filter_tools(self, patterns: List[str]) -> Dict[str, MCPToolInfo]:
        """按模式过滤工具

        支持通配符，如:
        - "database/*" 匹配所有 database 下的工具
        - "filesystem/compress" 精确匹配

        Args:
            patterns: 模式列表

        Returns:
            过滤后的工具字典
        """
        filtered = {}

        for tool_id, tool_info in self._tools.items():
            for pattern in patterns:
                if fnmatch.fnmatch(tool_id, pattern):
                    filtered[tool_id] = tool_info
                    break

        return filtered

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

    def tool_exists(self, tool_id: str) -> bool:
        """检查工具是否存在

        Args:
            tool_id: 工具标识符

        Returns:
            是否存在
        """
        return tool_id in self._tools
