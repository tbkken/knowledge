# 入门指南

## 安装

### 前置要求

- Python 3.10+
- pip 或 Poetry

### 安装步骤

1. 克隆仓库

```bash
git clone <repository-url>
cd task-orchestrator
```

2. 安装依赖

使用 pip:
```bash
pip install anthropic click pyyaml pydantic rich pytest pytest-asyncio pytest-mock
```

或使用 Poetry:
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
python -m orchestrator.cli skills list
```

### 2. 查看 Skill 详情

```bash
python -m orchestrator.cli skills show file-processing
```

### 3. 执行任务

```bash
python -m orchestrator.cli run --skill file-processing "压缩文件"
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

## MCP Tools

```yaml
tools:
  - filesystem/read
  - filesystem/write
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

### 测试 Skill

```bash
python -m orchestrator.cli skills show my-skill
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
