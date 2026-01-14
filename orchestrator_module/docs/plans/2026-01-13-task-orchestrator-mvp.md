# 智能任务编排系统 MVP 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个基于自然语言和 MCP 工具的智能任务编排系统 MVP，支持 Skill 定义、LLM 动态编排和串行执行

**Architecture:** 采用模块化设计，核心包括 Skill 解析器、工具注册中心、LLM 编排器、执行引擎和 CLI。使用 Python 3.10+ 异步架构，集成 Claude API 和 MCP SDK

**Tech Stack:** Python 3.10+, Poetry, Click, Pydantic, PyYAML, Rich, Anthropic SDK, MCP SDK, Pytest

---

## Task 1: 项目初始化

**Files:**
- Create: `pyproject.toml`
- Create: `orchestrator/__init__.py`
- Create: `tests/__init__.py`
- Create: `.gitignore`
- Create: `README.md`

**Step 1: 创建 pyproject.toml**

在项目根目录创建 Poetry 配置文件。

```toml
[tool.poetry]
name = "task-orchestrator"
version = "0.1.0"
description = "智能任务编排系统 - AI驱动的MCP工具编排框架"
authors = ["Your Name <your.email@example.com>"]
readme = "README.md"
packages = [{include = "orchestrator"}]

[tool.poetry.dependencies]
python = "^3.10"
anthropic = "^0.18.0"
click = "^8.1.0"
pyyaml = "^6.0"
pydantic = "^2.0"
rich = "^13.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
pytest-mock = "^3.11.0"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"

[tool.poetry.scripts]
orchestrator = "orchestrator.cli:main"
```

**Step 2: 创建目录结构**

Run: `mkdir -p orchestrator/core orchestrator/mcp orchestrator/utils tests/core tests/mcp tests/utils skills`

**Step 3: 创建 __init__.py 文件**

```bash
touch orchestrator/__init__.py
touch orchestrator/core/__init__.py
touch orchestrator/mcp/__init__.py
touch orchestrator/utils/__init__.py
touch tests/__init__.py
touch tests/core/__init__.py
touch tests/mcp/__init__.py
touch tests/utils/__init__.py
```

**Step 4: 创建 .gitignore**

```
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/
.coverage
htmlcov/
dist/
build/
*.egg-info/
.venv/
venv/
.env
*.log
.DS_Store
```

**Step 5: 创建基础 README.md**

```markdown
# Task Orchestrator

智能任务编排系统 - 通过自然语言和 MCP 工具实现任务自动化

## 安装

```bash
poetry install
```

## 使用

```bash
orchestrator run --skill <skill-name> "<自然语言需求>"
```

## 开发

```bash
# 运行测试
poetry run pytest

# 安装依赖
poetry install
```
```

**Step 6: 初始化 Poetry 环境**

Run: `poetry install`
Expected: 依赖安装成功，虚拟环境创建完成

**Step 7: Commit**

```bash
git init
git add .
git commit -m "feat: 初始化项目结构和依赖配置"
```

---

## Task 2: 上下文管理器

**Files:**
- Create: `orchestrator/core/context.py`
- Create: `tests/core/test_context.py`

**Step 1: 编写上下文管理器测试**

Create: `tests/core/test_context.py`

```python
import pytest
from orchestrator.core.context import ExecutionContext


def test_context_set_and_get():
    """测试基本的设置和获取"""
    ctx = ExecutionContext()
    ctx.set("key1", "value1")
    assert ctx.get("key1") == "value1"


def test_context_get_nonexistent_key():
    """测试获取不存在的键"""
    ctx = ExecutionContext()
    with pytest.raises(KeyError):
        ctx.get("nonexistent")


def test_context_nested_set():
    """测试嵌套数据设置"""
    ctx = ExecutionContext()
    ctx.set("result", {"file_path": "/tmp/test.txt", "size": 1024})
    assert ctx.get("result")["file_path"] == "/tmp/test.txt"


def test_context_resolve_variable():
    """测试变量引用解析"""
    ctx = ExecutionContext()
    ctx.set("db_file", "/tmp/backup.sql")

    resolved = ctx.resolve("${context.db_file}")
    assert resolved == "/tmp/backup.sql"


def test_context_resolve_nested_variable():
    """测试嵌套变量引用解析"""
    ctx = ExecutionContext()
    ctx.set("result", {"file_path": "/tmp/test.txt"})

    resolved = ctx.resolve("${context.result.file_path}")
    assert resolved == "/tmp/test.txt"


def test_context_resolve_in_dict():
    """测试字典中的变量引用解析"""
    ctx = ExecutionContext()
    ctx.set("input_file", "/tmp/input.txt")

    params = {"file": "${context.input_file}", "format": "json"}
    resolved = ctx.resolve_params(params)

    assert resolved["file"] == "/tmp/input.txt"
    assert resolved["format"] == "json"


def test_context_to_dict():
    """测试导出为字典"""
    ctx = ExecutionContext()
    ctx.set("key1", "value1")
    ctx.set("key2", {"nested": "value2"})

    data = ctx.to_dict()
    assert data["key1"] == "value1"
    assert data["key2"]["nested"] == "value2"
```

**Step 2: 运行测试验证失败**

Run: `poetry run pytest tests/core/test_context.py -v`
Expected: 所有测试失败，因为 ExecutionContext 类不存在

**Step 3: 实现上下文管理器**

Create: `orchestrator/core/context.py`

```python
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
```

**Step 4: 运行测试验证通过**

Run: `poetry run pytest tests/core/test_context.py -v`
Expected: 所有测试通过

**Step 5: Commit**

```bash
git add orchestrator/core/context.py tests/core/test_context.py
git commit -m "feat: 实现执行上下文管理器，支持变量引用解析"
```

---

## Task 3: Skill 数据模型

**Files:**
- Create: `orchestrator/core/models.py`
- Create: `tests/core/test_models.py`

**Step 1: 编写数据模型测试**

Create: `tests/core/test_models.py`

```python
import pytest
from pydantic import ValidationError
from orchestrator.core.models import (
    SkillMetadata,
    SkillConfig,
    ExecutionStep,
    ExecutionPlan,
)


def test_skill_metadata_valid():
    """测试有效的 Skill 元数据"""
    metadata = SkillMetadata(
        name="test-skill",
        version="1.0.0",
        author="test",
        description="Test skill"
    )
    assert metadata.name == "test-skill"
    assert metadata.version == "1.0.0"


def test_skill_metadata_missing_required():
    """测试缺少必需字段"""
    with pytest.raises(ValidationError):
        SkillMetadata(name="test")


def test_skill_config_valid():
    """测试有效的 Skill 配置"""
    config = SkillConfig(
        metadata=SkillMetadata(
            name="test",
            version="1.0.0",
            author="test",
            description="test"
        ),
        tools=["database/*", "filesystem/compress"],
        orchestration_guidelines="Test guidelines"
    )
    assert len(config.tools) == 2
    assert config.tools[0] == "database/*"


def test_execution_step_valid():
    """测试有效的执行步骤"""
    step = ExecutionStep(
        name="导出数据库",
        tool="database/export",
        params={"database": "test"},
        output="db_file",
        on_error="stop"
    )
    assert step.tool == "database/export"
    assert step.on_error == "stop"


def test_execution_step_with_retry():
    """测试带重试的执行步骤"""
    step = ExecutionStep(
        name="上传文件",
        tool="cloud/upload",
        params={"file": "test.txt"},
        on_error="retry",
        retry_count=3,
        retry_delay=5
    )
    assert step.on_error == "retry"
    assert step.retry_count == 3


def test_execution_step_invalid_on_error():
    """测试无效的错误处理策略"""
    with pytest.raises(ValidationError):
        ExecutionStep(
            name="test",
            tool="test/tool",
            params={},
            on_error="invalid"
        )


def test_execution_plan_valid():
    """测试有效的执行计划"""
    plan = ExecutionPlan(
        steps=[
            ExecutionStep(
                name="步骤1",
                tool="tool1",
                params={},
                on_error="stop"
            ),
            ExecutionStep(
                name="步骤2",
                tool="tool2",
                params={},
                on_error="continue"
            )
        ]
    )
    assert len(plan.steps) == 2


def test_execution_plan_empty():
    """测试空执行计划"""
    with pytest.raises(ValidationError):
        ExecutionPlan(steps=[])
```

**Step 2: 运行测试验证失败**

Run: `poetry run pytest tests/core/test_models.py -v`
Expected: 测试失败，因为模型类不存在

**Step 3: 实现数据模型**

Create: `orchestrator/core/models.py`

```python
"""数据模型定义

使用 Pydantic 定义 Skill、执行计划等数据结构
"""
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class SkillMetadata(BaseModel):
    """Skill 元数据"""
    name: str = Field(..., description="Skill 名称")
    version: str = Field(..., description="版本号")
    author: str = Field(..., description="作者")
    description: str = Field(..., description="描述")


class SkillConfig(BaseModel):
    """Skill 配置"""
    metadata: SkillMetadata = Field(..., description="元数据")
    tools: List[str] = Field(..., description="可用的 MCP 工具列表")
    orchestration_guidelines: str = Field(..., description="编排指导原则")


class ExecutionStep(BaseModel):
    """执行步骤"""
    name: str = Field(..., description="步骤名称")
    tool: str = Field(..., description="MCP 工具名称")
    params: Dict[str, Any] = Field(..., description="工具参数")
    output: Optional[str] = Field(None, description="保存到上下文的变量名")
    on_error: Literal["stop", "continue", "retry"] = Field(
        "stop",
        description="错误处理策略"
    )
    retry_count: Optional[int] = Field(None, description="重试次数")
    retry_delay: Optional[int] = Field(None, description="重试延迟（秒）")
    reasoning: Optional[str] = Field(None, description="为什么需要这一步")

    @field_validator('retry_count', 'retry_delay')
    @classmethod
    def validate_retry_fields(cls, v, info):
        """验证重试相关字段"""
        # 只在 on_error='retry' 时才需要这些字段
        return v


class ExecutionPlan(BaseModel):
    """执行计划"""
    steps: List[ExecutionStep] = Field(..., description="执行步骤列表")

    @field_validator('steps')
    @classmethod
    def validate_steps_not_empty(cls, v):
        """验证步骤列表不为空"""
        if not v:
            raise ValueError("执行计划至少需要一个步骤")
        return v
```

**Step 4: 运行测试验证通过**

Run: `poetry run pytest tests/core/test_models.py -v`
Expected: 所有测试通过

**Step 5: Commit**

```bash
git add orchestrator/core/models.py tests/core/test_models.py
git commit -m "feat: 实现 Skill 和执行计划的 Pydantic 数据模型"
```

---

## Task 4: Skill 解析器

**Files:**
- Create: `orchestrator/core/skill_loader.py`
- Create: `tests/core/test_skill_loader.py`
- Create: `skills/example-skill.md` (测试用)

**Step 1: 创建测试用 Skill 文件**

Create: `skills/example-skill.md`

```markdown
# 测试 Skill

这是一个测试用的 Skill

## Metadata

```yaml
name: test-skill
version: 1.0.0
author: test-author
description: 测试 Skill 描述
```
```

## MCP Tools

```yaml
tools:
  - test-server/tool1
  - test-server/tool2
```
```

## Orchestration Guidelines

你是一个测试专家。

### 能力范围
- 测试功能1
- 测试功能2

### 编排原则
1. 原则1
2. 原则2
```
```

**Step 2: 编写 Skill 解析器测试**

Create: `tests/core/test_skill_loader.py`

```python
import pytest
from pathlib import Path
from orchestrator.core.skill_loader import SkillLoader
from orchestrator.core.models import SkillConfig


def test_load_skill_from_file(tmp_path):
    """测试从文件加载 Skill"""
    # 创建测试 Skill 文件
    skill_content = """# Test Skill

Test description

## Metadata

```yaml
name: test-skill
version: 1.0.0
author: test
description: Test skill
```
```

## MCP Tools

```yaml
tools:
  - test/tool1
  - test/tool2
```
```

## Orchestration Guidelines

Test guidelines
```
"""

    skill_file = tmp_path / "test-skill.md"
    skill_file.write_text(skill_content, encoding='utf-8')

    loader = SkillLoader(skills_dir=tmp_path)
    config = loader.load_skill("test-skill")

    assert config.metadata.name == "test-skill"
    assert config.metadata.version == "1.0.0"
    assert len(config.tools) == 2
    assert "test/tool1" in config.tools


def test_load_nonexistent_skill():
    """测试加载不存在的 Skill"""
    loader = SkillLoader()
    with pytest.raises(FileNotFoundError):
        loader.load_skill("nonexistent-skill")


def test_parse_yaml_block():
    """测试解析 YAML 代码块"""
    loader = SkillLoader()
    content = """
Some text

```yaml
key1: value1
key2: value2
```
```

More text
"""
    result = loader._parse_yaml_block(content, "Some text")
    assert result["key1"] == "value1"
    assert result["key2"] == "value2"


def test_list_skills(tmp_path):
    """测试列出所有 Skills"""
    # 创建测试文件
    (tmp_path / "skill1.md").write_text("# Skill 1", encoding='utf-8')
    (tmp_path / "skill2.md").write_text("# Skill 2", encoding='utf-8')
    (tmp_path / "not-a-skill.txt").write_text("Not a skill", encoding='utf-8')

    loader = SkillLoader(skills_dir=tmp_path)
    skills = loader.list_skills()

    assert len(skills) == 2
    assert "skill1" in skills
    assert "skill2" in skills
    assert "not-a-skill" not in skills
```

**Step 3: 运行测试验证失败**

Run: `poetry run pytest tests/core/test_skill_loader.py -v`
Expected: 测试失败，因为 SkillLoader 类不存在

**Step 4: 实现 Skill 解析器**

Create: `orchestrator/core/skill_loader.py`

```python
"""Skill 加载器

从 Markdown 文件加载和解析 Skill 配置
"""
import re
import yaml
from pathlib import Path
from typing import Dict, List, Any
from orchestrator.core.models import SkillConfig, SkillMetadata


class SkillLoader:
    """Skill 加载器"""

    def __init__(self, skills_dir: Path = None):
        """初始化

        Args:
            skills_dir: Skills 目录路径，默认为项目根目录的 skills/
        """
        if skills_dir is None:
            # 获取项目根目录
            current_file = Path(__file__)
            project_root = current_file.parent.parent.parent
            skills_dir = project_root / "skills"

        self.skills_dir = Path(skills_dir)

    def load_skill(self, skill_name: str) -> SkillConfig:
        """加载 Skill 配置

        Args:
            skill_name: Skill 名称（不含 .md 后缀）

        Returns:
            SkillConfig 对象

        Raises:
            FileNotFoundError: Skill 文件不存在
        """
        skill_file = self.skills_dir / f"{skill_name}.md"

        if not skill_file.exists():
            raise FileNotFoundError(f"Skill file not found: {skill_file}")

        content = skill_file.read_text(encoding='utf-8')

        # 解析各个部分
        metadata_dict = self._parse_yaml_block(content, "## Metadata")
        tools_dict = self._parse_yaml_block(content, "## MCP Tools")
        guidelines = self._extract_section(content, "## Orchestration Guidelines")

        # 构造 SkillConfig
        metadata = SkillMetadata(**metadata_dict)

        return SkillConfig(
            metadata=metadata,
            tools=tools_dict.get("tools", []),
            orchestration_guidelines=guidelines
        )

    def _parse_yaml_block(self, content: str, section_header: str) -> Dict[str, Any]:
        """解析 YAML 代码块

        Args:
            content: Markdown 内容
            section_header: 章节标题（如 "## Metadata"）

        Returns:
            解析后的字典
        """
        # 找到章节
        pattern = rf'{re.escape(section_header)}.*?```yaml\n(.*?)\n```'
        match = re.search(pattern, content, re.DOTALL)

        if not match:
            return {}

        yaml_content = match.group(1)
        return yaml.safe_load(yaml_content)

    def _extract_section(self, content: str, section_header: str) -> str:
        """提取章节内容

        Args:
            content: Markdown 内容
            section_header: 章节标题

        Returns:
            章节内容
        """
        # 找到章节开始
        pattern = rf'{re.escape(section_header)}\n\n(.*?)(?=\n##|\Z)'
        match = re.search(pattern, content, re.DOTALL)

        if not match:
            return ""

        return match.group(1).strip()

    def list_skills(self) -> List[str]:
        """列出所有可用的 Skills

        Returns:
            Skill 名称列表
        """
        if not self.skills_dir.exists():
            return []

        skills = []
        for file in self.skills_dir.glob("*.md"):
            skills.append(file.stem)

        return sorted(skills)
```

**Step 5: 运行测试验证通过**

Run: `poetry run pytest tests/core/test_skill_loader.py -v`
Expected: 所有测试通过

**Step 6: Commit**

```bash
git add orchestrator/core/skill_loader.py tests/core/test_skill_loader.py skills/example-skill.md
git commit -m "feat: 实现 Skill Markdown 文件解析器"
```

---

## Task 5: Mock MCP 客户端（用于测试）

**Files:**
- Create: `orchestrator/mcp/client.py`
- Create: `tests/mcp/test_client.py`

**Step 1: 编写 MCP 客户端测试**

Create: `tests/mcp/test_client.py`

```python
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
```

**Step 2: 运行测试验证失败**

Run: `poetry run pytest tests/mcp/test_client.py -v`
Expected: 测试失败

**Step 3: 实现 Mock MCP 客户端**

Create: `orchestrator/mcp/client.py`

```python
"""MCP 客户端

与 MCP 服务器通信，调用工具
注意：当前为 Mock 实现，用于 MVP 测试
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
```

**Step 4: 运行测试验证通过**

Run: `poetry run pytest tests/mcp/test_client.py -v`
Expected: 所有测试通过

**Step 5: Commit**

```bash
git add orchestrator/mcp/client.py tests/mcp/test_client.py
git commit -m "feat: 实现 Mock MCP 客户端用于测试"
```

---

## Task 6: 工具注册中心

**Files:**
- Create: `orchestrator/core/tool_registry.py`
- Create: `tests/core/test_tool_registry.py`

**Step 1: 编写工具注册中心测试**

Create: `tests/core/test_tool_registry.py`

```python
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
```

**Step 2: 运行测试验证失败**

Run: `poetry run pytest tests/core/test_tool_registry.py -v`
Expected: 测试失败

**Step 3: 实现工具注册中心**

Create: `orchestrator/core/tool_registry.py`

```python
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
```

**Step 4: 运行测试验证通过**

Run: `poetry run pytest tests/core/test_tool_registry.py -v`
Expected: 所有测试通过

**Step 5: Commit**

```bash
git add orchestrator/core/tool_registry.py tests/core/test_tool_registry.py
git commit -m "feat: 实现工具注册中心，支持模式匹配过滤"
```

---

## Task 7: LLM 编排器

**Files:**
- Create: `orchestrator/core/llm_planner.py`
- Create: `tests/core/test_llm_planner.py`
- Create: `orchestrator/utils/config.py`

**Step 1: 创建配置管理**

Create: `orchestrator/utils/config.py`

```python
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
        return os.getenv("ANTHROPIC_API_KEY")

    @staticmethod
    def get_llm_model() -> str:
        """获取 LLM 模型名称

        Returns:
            模型名称
        """
        return os.getenv("ORCHESTRATOR_LLM_MODEL", "claude-sonnet-4-20250514")
```

**Step 2: 编写 LLM 编排器测试**

Create: `tests/core/test_llm_planner.py`

```python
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


@pytest.mark.asyncio
async def test_generate_plan(skill_config, mock_tools):
    """测试生成执行计划"""
    # Mock Anthropic API 响应
    mock_response = Mock()
    mock_response.content = [
        Mock(text='{"steps": [{"name": "步骤1", "tool": "test/tool1", "params": {"param1": "value"}, "on_error": "stop"}]}')
    ]

    with patch('anthropic.AsyncAnthropic') as mock_anthropic_class:
        mock_client = AsyncMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_anthropic_class.return_value = mock_client

        planner = LLMPlanner(api_key="test-key")
        plan = await planner.generate_plan(
            skill=skill_config,
            available_tools=mock_tools,
            user_request="执行测试任务"
        )

        assert isinstance(plan, ExecutionPlan)
        assert len(plan.steps) == 1
        assert plan.steps[0].tool == "test/tool1"


@pytest.mark.asyncio
async def test_generate_plan_without_api_key():
    """测试没有 API Key 时的行为"""
    planner = LLMPlanner(api_key=None)

    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        await planner.generate_plan(
            skill=SkillConfig(
                metadata=SkillMetadata(name="t", version="1", author="t", description="t"),
                tools=[],
                orchestration_guidelines=""
            ),
            available_tools={},
            user_request="test"
        )


def test_build_prompt(skill_config, mock_tools):
    """测试构建 Prompt"""
    planner = LLMPlanner(api_key="test-key")

    system_prompt, user_prompt = planner._build_prompt(
        skill=skill_config,
        available_tools=mock_tools,
        user_request="执行测试"
    )

    assert "任务编排专家" in system_prompt
    assert "Test guidelines" in system_prompt
    assert "test/tool1" in system_prompt
    assert "执行测试" in user_prompt
```

**Step 3: 运行测试验证失败**

Run: `poetry run pytest tests/core/test_llm_planner.py -v`
Expected: 测试失败

**Step 4: 实现 LLM 编排器**

Create: `orchestrator/core/llm_planner.py`

```python
"""LLM 编排器

使用大模型生成执行计划
"""
import json
from typing import Dict, Tuple, Optional
import anthropic
from orchestrator.core.models import SkillConfig, ExecutionPlan
from orchestrator.mcp.client import MCPToolInfo
from orchestrator.utils.config import Config


class LLMPlanner:
    """LLM 编排器"""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """初始化

        Args:
            api_key: Anthropic API Key，为 None 则从环境变量读取
            model: 模型名称，为 None 则使用默认配置
        """
        self.api_key = api_key or Config.get_anthropic_api_key()
        self.model = model or Config.get_llm_model()

        if self.api_key:
            self.client = anthropic.AsyncAnthropic(api_key=self.api_key)
        else:
            self.client = None

    async def generate_plan(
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
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt}
            ]
        )

        # 解析响应
        plan_json = response.content[0].text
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
```

**Step 5: 运行测试验证通过**

Run: `poetry run pytest tests/core/test_llm_planner.py -v`
Expected: 所有测试通过

**Step 6: Commit**

```bash
git add orchestrator/core/llm_planner.py tests/core/test_llm_planner.py orchestrator/utils/config.py
git commit -m "feat: 实现 LLM 编排器，生成动态执行计划"
```

---

## Task 8: 执行引擎

**Files:**
- Create: `orchestrator/core/executor.py`
- Create: `tests/core/test_executor.py`

**Step 1: 编写执行引擎测试**

Create: `tests/core/test_executor.py`

```python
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
```

**Step 2: 运行测试验证失败**

Run: `poetry run pytest tests/core/test_executor.py -v`
Expected: 测试失败

**Step 3: 实现执行引擎**

Create: `orchestrator/core/executor.py`

```python
"""执行引擎

按计划执行任务步骤
"""
import asyncio
from typing import Optional
from rich.console import Console
from orchestrator.core.models import ExecutionPlan, ExecutionStep
from orchestrator.core.context import ExecutionContext
from orchestrator.mcp.client import MCPClient


console = Console()


class ExecutionEngine:
    """执行引擎"""

    def __init__(self, mcp_client: MCPClient):
        """初始化

        Args:
            mcp_client: MCP 客户端
        """
        self.mcp_client = mcp_client

    async def execute(self, plan: ExecutionPlan) -> ExecutionContext:
        """执行计划

        Args:
            plan: 执行计划

        Returns:
            执行上下文

        Raises:
            Exception: 当步骤失败且 on_error='stop' 时
        """
        context = ExecutionContext()

        for i, step in enumerate(plan.steps, 1):
            console.print(f"[cyan]→ 步骤 {i}/{len(plan.steps)}: {step.name}[/cyan]")

            try:
                await self._execute_step(step, context)
                console.print(f"[green]✓ 步骤 {i}/{len(plan.steps)}: {step.name} [完成][/green]")

            except Exception as e:
                console.print(f"[red]✗ 步骤 {i}/{len(plan.steps)}: {step.name} [失败][/red]")
                console.print(f"[red]  错误: {str(e)}[/red]")

                if step.on_error == "stop":
                    raise
                elif step.on_error == "continue":
                    console.print("[yellow]  继续执行后续步骤...[/yellow]")
                    continue
                elif step.on_error == "retry":
                    # 简化版重试逻辑
                    retry_count = step.retry_count or 3
                    retry_delay = step.retry_delay or 5

                    for attempt in range(retry_count):
                        console.print(f"[yellow]  重试 {attempt + 1}/{retry_count}...[/yellow]")
                        await asyncio.sleep(retry_delay)

                        try:
                            await self._execute_step(step, context)
                            console.print(f"[green]✓ 步骤 {i}/{len(plan.steps)}: {step.name} [重试成功][/green]")
                            break
                        except Exception:
                            if attempt == retry_count - 1:
                                raise

        return context

    async def _execute_step(self, step: ExecutionStep, context: ExecutionContext):
        """执行单个步骤

        Args:
            step: 执行步骤
            context: 执行上下文
        """
        # 解析参数中的变量引用
        resolved_params = context.resolve_params(step.params)

        # 调用 MCP 工具
        result = await self.mcp_client.call_tool(step.tool, resolved_params)

        # 保存结果到上下文
        if step.output:
            context.set(step.output, result)
            console.print(f"[dim]  → context.{step.output} = {result}[/dim]")
```

**Step 4: 运行测试验证通过**

Run: `poetry run pytest tests/core/test_executor.py -v`
Expected: 所有测试通过

**Step 5: Commit**

```bash
git add orchestrator/core/executor.py tests/core/test_executor.py
git commit -m "feat: 实现执行引擎，支持串行执行和错误处理"
```

---

## Task 9: CLI 入口

**Files:**
- Create: `orchestrator/cli.py`
- Create: `tests/test_cli.py`

**Step 1: 编写 CLI 测试**

Create: `tests/test_cli.py`

```python
import pytest
from click.testing import CliRunner
from orchestrator.cli import cli


def test_cli_version():
    """测试版本信息"""
    runner = CliRunner()
    result = runner.invoke(cli, ['--version'])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_cli_help():
    """测试帮助信息"""
    runner = CliRunner()
    result = runner.invoke(cli, ['--help'])
    assert result.exit_code == 0
    assert "orchestrator" in result.output.lower()


def test_skills_list_command():
    """测试 skills list 命令"""
    runner = CliRunner()
    result = runner.invoke(cli, ['skills', 'list'])
    assert result.exit_code == 0


def test_tools_list_command():
    """测试 tools list 命令"""
    runner = CliRunner()
    result = runner.invoke(cli, ['tools', 'list'])
    assert result.exit_code == 0
```

**Step 2: 运行测试验证失败**

Run: `poetry run pytest tests/test_cli.py -v`
Expected: 测试失败

**Step 3: 实现 CLI**

Create: `orchestrator/cli.py`

```python
"""CLI 入口

命令行接口
"""
import asyncio
import click
from rich.console import Console
from rich.table import Table
from orchestrator.core.skill_loader import SkillLoader
from orchestrator.core.tool_registry import ToolRegistry
from orchestrator.core.llm_planner import LLMPlanner
from orchestrator.core.executor import ExecutionEngine
from orchestrator.mcp.client import MCPClient


console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """智能任务编排系统

    通过自然语言和 MCP 工具实现任务自动化
    """
    pass


@cli.command()
@click.option('--skill', required=True, help='Skill 名称')
@click.argument('request')
def run(skill: str, request: str):
    """执行任务

    示例: orchestrator run --skill database-ops "备份数据库"
    """
    asyncio.run(_run_task(skill, request))


async def _run_task(skill_name: str, user_request: str):
    """执行任务的异步实现"""
    try:
        # 1. 加载 Skill
        console.print(f"[cyan]🔍 加载 skill: {skill_name}[/cyan]")
        skill_loader = SkillLoader()
        skill = skill_loader.load_skill(skill_name)

        # 2. 初始化 MCP 客户端和工具注册中心
        console.print("[cyan]📦 初始化工具注册中心...[/cyan]")
        mcp_client = MCPClient()

        # TODO: 从配置加载真实的 MCP 工具
        # 当前使用 Mock 工具用于演示
        console.print("[yellow]⚠️  当前使用 Mock 工具（开发模式）[/yellow]")

        registry = ToolRegistry(mcp_client)
        registry.refresh()

        # 3. 过滤工具
        available_tools = registry.filter_tools(skill.tools)
        console.print(f"[cyan]📦 加载 MCP 工具: {len(available_tools)} 个工具[/cyan]")

        # 4. 生成执行计划
        console.print("[cyan]🤔 分析任务需求...[/cyan]")
        planner = LLMPlanner()
        plan = await planner.generate_plan(skill, available_tools, user_request)

        # 5. 显示计划
        console.print("\n[bold]📋 生成执行计划:[/bold]")
        for i, step in enumerate(plan.steps, 1):
            console.print(f"  {i}. {step.name} ({step.tool})")
            if step.reasoning:
                console.print(f"     [dim]理由: {step.reasoning}[/dim]")

        # 6. 确认执行
        if not click.confirm("\n确认执行?", default=True):
            console.print("[yellow]已取消[/yellow]")
            return

        # 7. 执行
        console.print("\n[bold]⚙️  执行中...[/bold]")
        engine = ExecutionEngine(mcp_client)
        context = await engine.execute(plan)

        console.print("\n[bold green]✅ 任务完成![/bold green]")

    except FileNotFoundError as e:
        console.print(f"[red]错误: {e}[/red]")
        console.print("[yellow]提示: 使用 'orchestrator skills list' 查看可用的 skills[/yellow]")
    except Exception as e:
        console.print(f"[red]错误: {e}[/red]")
        import traceback
        console.print(f"[dim]{traceback.format_exc()}[/dim]")


@cli.group()
def skills():
    """管理 Skills"""
    pass


@skills.command('list')
def skills_list():
    """列出所有 Skills"""
    loader = SkillLoader()
    skill_names = loader.list_skills()

    if not skill_names:
        console.print("[yellow]没有找到 skills[/yellow]")
        return

    table = Table(title="可用的 Skills")
    table.add_column("名称", style="cyan")

    for name in skill_names:
        table.add_row(name)

    console.print(table)


@skills.command('show')
@click.argument('name')
def skills_show(name: str):
    """查看 Skill 详情"""
    try:
        loader = SkillLoader()
        skill = loader.load_skill(name)

        console.print(f"\n[bold]{skill.metadata.name}[/bold]")
        console.print(f"版本: {skill.metadata.version}")
        console.print(f"作者: {skill.metadata.author}")
        console.print(f"描述: {skill.metadata.description}")
        console.print(f"\n可用工具:")
        for tool in skill.tools:
            console.print(f"  - {tool}")

    except FileNotFoundError:
        console.print(f"[red]Skill '{name}' 不存在[/red]")


@cli.group()
def tools():
    """管理工具"""
    pass


@tools.command('list')
def tools_list():
    """列出所有已注册的 MCP 工具"""
    # 初始化
    client = MCPClient()
    registry = ToolRegistry(client)
    registry.refresh()

    all_tools = registry.list_tools()

    if not all_tools:
        console.print("[yellow]没有找到工具[/yellow]")
        console.print("[dim]提示: 配置 MCP 服务器以加载工具[/dim]")
        return

    table = Table(title="已注册的 MCP 工具")
    table.add_column("工具 ID", style="cyan")
    table.add_column("描述", style="white")

    for tool_id, tool_info in all_tools.items():
        table.add_row(tool_id, tool_info.description)

    console.print(table)


def main():
    """入口函数"""
    cli()


if __name__ == '__main__':
    main()
```

**Step 4: 运行测试验证通过**

Run: `poetry run pytest tests/test_cli.py -v`
Expected: 所有测试通过

**Step 5: 测试 CLI 命令**

Run: `poetry run orchestrator --help`
Expected: 显示帮助信息

Run: `poetry run orchestrator skills list`
Expected: 列出可用的 skills

**Step 6: Commit**

```bash
git add orchestrator/cli.py tests/test_cli.py
git commit -m "feat: 实现 CLI 命令行接口"
```

---

## Task 10: 创建示例 Skill

**Files:**
- Create: `skills/file-processing.md`

**Step 1: 创建文件处理 Skill**

Create: `skills/file-processing.md`

```markdown
# 文件处理 Skill

处理文件相关的任务，包括复制、移动、压缩、解压等操作

## Metadata

```yaml
name: file-processing
version: 1.0.0
author: Task Orchestrator Team
description: 处理文件的复制、移动、压缩等操作
```
```

## MCP Tools

```yaml
tools:
  - filesystem/read
  - filesystem/write
  - filesystem/copy
  - filesystem/move
  - filesystem/delete
  - filesystem/compress
  - filesystem/decompress
```
```

## Orchestration Guidelines

你是一个文件处理专家，负责帮助用户完成文件相关任务。

### 能力范围
- 文件的读取和写入
- 文件的复制和移动
- 文件的压缩和解压
- 文件的删除

### 编排原则
1. 在删除文件前，建议先备份
2. 压缩大文件时，先检查磁盘空间
3. 移动文件时，确保目标目录存在
4. 批量操作时，失败的文件不应影响其他文件的处理

### 安全约束
- 删除操作必须谨慎，建议设置 on_error='stop'
- 不要操作系统关键目录（如 /system, C:\Windows 等）
- 大文件操作建议添加进度提示

### 示例场景

**用户说**: "压缩 /tmp/data 目录"
**编排**:
1. 检查目录是否存在
2. 压缩目录
3. 验证压缩文件

**用户说**: "备份日志文件并压缩"
**编排**:
1. 复制日志文件到备份目录
2. 压缩备份文件
3. 删除原始文件（可选）
```
```

**Step 2: 测试 Skill**

Run: `poetry run orchestrator skills show file-processing`
Expected: 显示 Skill 详细信息

**Step 3: Commit**

```bash
git add skills/file-processing.md
git commit -m "feat: 添加文件处理示例 Skill"
```

---

## Task 11: 集成测试

**Files:**
- Create: `tests/integration/test_e2e.py`

**Step 1: 编写端到端测试**

Create: `tests/integration/__init__.py` (空文件)

Create: `tests/integration/test_e2e.py`

```python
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
```

**Step 2: 运行集成测试**

Run: `poetry run pytest tests/integration/ -v -m integration`
Expected: 所有集成测试通过

**Step 3: Commit**

```bash
git add tests/integration/
git commit -m "feat: 添加端到端集成测试"
```

---

## Task 12: 文档和收尾

**Files:**
- Update: `README.md`
- Create: `docs/getting-started.md`

**Step 1: 更新 README**

Update: `README.md`

```markdown
# Task Orchestrator

智能任务编排系统 - 通过自然语言和 MCP 工具实现任务自动化

## 特性

- 🗣️ **自然语言驱动**: 用自然语言描述需求，无需编写复杂配置
- 🤖 **智能编排**: AI 大模型动态生成执行计划
- 🛠️ **MCP 工具集成**: 基于 MCP 协议，轻松扩展工具能力
- 📦 **Skill 系统**: 通过 Skill 定义能力域，控制复杂度
- 🔄 **灵活错误处理**: 支持停止、继续、重试等多种策略

## 安装

```bash
# 克隆仓库
git clone <repository-url>
cd task-orchestrator

# 安装依赖
poetry install

# 配置 API Key
export ANTHROPIC_API_KEY=your_api_key_here
```

## 快速开始

```bash
# 列出可用的 Skills
poetry run orchestrator skills list

# 查看 Skill 详情
poetry run orchestrator skills show file-processing

# 执行任务
poetry run orchestrator run --skill file-processing "压缩 /tmp/data 目录"
```

## 使用示例

### 文件处理

```bash
orchestrator run --skill file-processing "备份日志文件并压缩"
```

### 创建自定义 Skill

在 `skills/` 目录创建 Markdown 文件：

```markdown
# 我的 Skill

Skill 描述

## Metadata

```yaml
name: my-skill
version: 1.0.0
author: your-name
description: Skill 描述
```
```

## MCP Tools

```yaml
tools:
  - server/tool1
  - server/tool2
```
```

## Orchestration Guidelines

编排指导原则...
```
```

## 开发

```bash
# 运行测试
poetry run pytest

# 运行特定测试
poetry run pytest tests/core/

# 运行集成测试
poetry run pytest -m integration
```

## 架构

- **Skill 解析器**: 读取 Markdown 格式的 Skill 定义
- **工具注册中心**: 管理和发现 MCP 工具
- **LLM 编排器**: 使用 Claude API 生成执行计划
- **执行引擎**: 串行执行步骤，管理上下文和错误处理
- **CLI**: 命令行接口

## 配置

### 环境变量

- `ANTHROPIC_API_KEY`: Claude API Key（必需）
- `ORCHESTRATOR_LLM_MODEL`: LLM 模型名称（可选，默认 claude-sonnet-4-20250514）

## 贡献

欢迎贡献！请查看 [CONTRIBUTING.md](CONTRIBUTING.md)

## 许可证

MIT License
```

**Step 2: 创建入门文档**

Create: `docs/getting-started.md`

```markdown
# 入门指南

## 安装

### 前置要求

- Python 3.10+
- Poetry

### 安装步骤

1. 克隆仓库

```bash
git clone <repository-url>
cd task-orchestrator
```

2. 安装依赖

```bash
poetry install
```

3. 配置 API Key

```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

## 第一个任务

### 1. 查看可用 Skills

```bash
poetry run orchestrator skills list
```

### 2. 查看 Skill 详情

```bash
poetry run orchestrator skills show file-processing
```

### 3. 执行任务

```bash
poetry run orchestrator run --skill file-processing "压缩文件"
```

## 创建自定义 Skill

### Skill 文件结构

Skill 使用 Markdown 格式，包含三个主要部分：

1. **Metadata**: 基本信息（名称、版本、作者等）
2. **MCP Tools**: 可用的工具列表
3. **Orchestration Guidelines**: 编排指导原则

### 示例

创建 `skills/my-skill.md`:

```markdown
# 我的第一个 Skill

这是一个示例 Skill

## Metadata

```yaml
name: my-skill
version: 1.0.0
author: Your Name
description: 我的第一个 Skill
```
```

## MCP Tools

```yaml
tools:
  - filesystem/read
  - filesystem/write
```
```

## Orchestration Guidelines

你是一个文件操作专家。

### 能力范围
- 读取文件
- 写入文件

### 编排原则
1. 读取前检查文件是否存在
2. 写入时确保目录存在
```
```

### 测试 Skill

```bash
poetry run orchestrator skills show my-skill
```

## 常见问题

### Q: 如何配置 MCP 服务器？

A: 当前版本使用 Mock 工具。未来版本将支持配置真实的 MCP 服务器。

### Q: 如何调试执行计划？

A: 执行时会显示详细的步骤信息和上下文变量。

### Q: 支持哪些错误处理策略？

A: 支持三种策略：
- `stop`: 失败立即停止（默认）
- `continue`: 忽略错误继续
- `retry`: 自动重试

## 下一步

- 阅读[设计文档](plans/2026-01-13-intelligent-task-orchestration-design.md)
- 探索更多示例 Skills
- 贡献自己的 Skill
```

**Step 3: 运行所有测试**

Run: `poetry run pytest -v`
Expected: 所有测试通过

**Step 4: 最终 Commit**

```bash
git add README.md docs/getting-started.md
git commit -m "docs: 更新 README 和入门文档"
```

---

## 总结

### 完成的功能

✅ 项目初始化和依赖配置
✅ 上下文管理器（变量引用解析）
✅ Skill 数据模型（Pydantic）
✅ Skill 解析器（Markdown → 配置）
✅ Mock MCP 客户端
✅ 工具注册中心（模式匹配过滤）
✅ LLM 编排器（Claude API 集成）
✅ 执行引擎（串行执行 + 错误处理）
✅ CLI 命令行接口
✅ 示例 Skill
✅ 集成测试
✅ 文档

### 使用方法

```bash
# 安装
poetry install

# 配置
export ANTHROPIC_API_KEY=your_key

# 运行
poetry run orchestrator run --skill file-processing "处理文件"
```

### 测试覆盖

- 单元测试：所有核心模块
- 集成测试：端到端工作流
- 测试命令：`poetry run pytest -v`

### 下一步建议

1. 集成真实的 MCP SDK
2. 添加执行历史和恢复功能
3. 实现流式输出
4. 添加更多示例 Skills
5. 优化错误提示和调试体验
