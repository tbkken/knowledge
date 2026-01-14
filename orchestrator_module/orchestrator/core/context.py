"""执行上下文管理器

管理任务执行过程中的变量和数据传递
"""
import re
from typing import Any, Dict


class ExecutionContext:
    """执行上下文

    存储任务步骤间传递的数据，支持变量引用解析
    """

    def __init__(self):
        self._data: Dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        """设置上下文变量

        Args:
            key: 变量名
            value: 变量值
        """
        self._data[key] = value

    def get(self, key: str) -> Any:
        """获取上下文变量

        Args:
            key: 变量名

        Returns:
            变量值

        Raises:
            KeyError: 变量不存在
        """
        if key not in self._data:
            raise KeyError(f"Context variable '{key}' not found")
        return self._data[key]

    def resolve(self, value: str) -> Any:
        """解析变量引用

        支持格式：
        - ${context.variable_name}
        - ${context.nested.path}

        Args:
            value: 可能包含变量引用的字符串

        Returns:
            解析后的值
        """
        if not isinstance(value, str):
            return value

        # 匹配 ${context.xxx} 格式
        pattern = r'\$\{context\.([^}]+)\}'
        match = re.match(pattern, value)

        if not match:
            return value

        # 提取变量路径
        var_path = match.group(1)
        parts = var_path.split('.')

        # 解析嵌套路径
        result = self._data
        for part in parts:
            if isinstance(result, dict):
                result = result[part]
            else:
                raise KeyError(f"Cannot access '{part}' in non-dict value")

        return result

    def resolve_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """解析参数字典中的变量引用

        Args:
            params: 参数字典

        Returns:
            解析后的参数字典
        """
        resolved = {}
        for key, value in params.items():
            if isinstance(value, str):
                resolved[key] = self.resolve(value)
            elif isinstance(value, dict):
                resolved[key] = self.resolve_params(value)
            elif isinstance(value, list):
                resolved[key] = [
                    self.resolve(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                resolved[key] = value
        return resolved

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典

        Returns:
            上下文数据字典
        """
        return self._data.copy()
