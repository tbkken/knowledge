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

# 安装依赖（使用 pip）
pip install anthropic click pyyaml pydantic rich pytest pytest-asyncio pytest-mock

# 或者使用 poetry
poetry install

# 配置 API Key
export ANTHROPIC_API_KEY=your_api_key_here
```

## 快速开始

```bash
# 列出可用的 Skills
python -m orchestrator.cli skills list

# 查看 Skill 详情
python -m orchestrator.cli skills show file-processing

# 执行任务
python -m orchestrator.cli run --skill file-processing "压缩 /tmp/data 目录"
```

## 使用示例

### 文件处理

```bash
python -m orchestrator.cli run --skill file-processing "备份日志文件并压缩"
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

## MCP Tools

```yaml
tools:
  - server/tool1
  - server/tool2
```

## Orchestration Guidelines

编排指导原则...
```

## 开发

```bash
# 运行测试
python -m pytest

# 运行特定测试
python -m pytest tests/core/

# 运行集成测试
python -m pytest -m integration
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
