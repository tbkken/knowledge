# 智能任务编排系统设计文档

**日期**: 2026-01-13
**版本**: 1.0
**状态**: 设计阶段

## 概述

智能任务编排系统是一个 AI Agent 框架，用户通过自然语言描述需求，系统利用大模型理解语义、发现可用的 MCP 工具、动态生成执行计划并执行。

### 核心理念

- **自然语言驱动**: 用户不需要编写静态配置文件，直接用自然语言表达需求
- **智能编排**: 大模型根据语义动态生成执行计划，而非固定的 1-2-3 步骤
- **Skill 定义能力域**: 通过 Skill 限定工具范围和提供领域知识，控制 token 消耗
- **MCP 生态集成**: 基于 MCP 协议，可以调用各种 MCP 工具完成任务

### 典型使用场景

```bash
# 用户描述需求
$ orchestrator run --skill database-ops "备份数据库并压缩，不需要发通知"

# 系统理解语义，动态生成计划
📋 生成执行计划:
  1. 导出数据库 (database/export)
  2. 压缩文件 (filesystem/compress)
  # 注意：系统理解了"不需要发通知"，没有生成通知步骤

# 执行计划
✓ 完成
```

## 整体架构

### 系统组件

```
┌─────────────────────────────────────────────────┐
│              CLI 用户界面                        │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│           Skill 解析器                          │
│  - 读取 Skill markdown 文件                     │
│  - 提取工具范围和编排指导                        │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│          工具注册中心                            │
│  - 连接 MCP 服务器                              │
│  - 发现和缓存工具列表                            │
│  - 根据 Skill 过滤工具                          │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│          LLM 编排器                             │
│  - 构造 Prompt (Skill + 工具 + 用户需求)        │
│  - 调用大模型生成执行计划                        │
│  - 验证计划有效性                                │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│          执行引擎                                │
│  - 按计划串行执行步骤                            │
│  - 管理上下文和变量传递                          │
│  - 错误处理和重试                                │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│          MCP 客户端                             │
│  - 连接各个 MCP 服务器                          │
│  - 调用工具并返回结果                            │
└─────────────────────────────────────────────────┘
```

### 核心工作流程

1. **用户输入**: `orchestrator run --skill <skill-name> "<自然语言需求>"`
2. **加载 Skill**: 解析 Skill 文件，获取工具范围和编排指导
3. **工具发现**: 从注册中心获取 Skill 指定的 MCP 工具定义
4. **LLM 编排**:
   - 构造 Prompt = Skill 指导 + 精简工具列表 + 用户需求
   - 调用大模型生成 JSON 格式的执行计划
5. **计划验证**: 检查工具存在性、参数合法性
6. **执行**: 串行执行每个步骤，管理上下文，处理错误
7. **返回结果**: 显示执行日志和最终结果

## Skill 格式定义

Skill 使用 Markdown 格式定义，包含三个核心部分：

### 完整示例

```markdown
# Skill 名称：数据库管理

数据库的备份、恢复、迁移等操作

## Metadata

```yaml
name: database-ops
version: 1.0.0
author: your-name
description: 处理各种数据库相关任务
```
```

## MCP Tools

```yaml
tools:
  - database/*              # 加载所有 database 相关工具
  - filesystem/compress     # 加载特定工具
  - filesystem/copy
  - cloud-storage/*
  - notification/send
```
```

## Orchestration Guidelines

你是一个数据库管理专家，负责帮助用户完成数据库相关任务。

### 能力范围
- 数据库备份和恢复
- 数据导出和导入
- 数据库迁移
- 定期维护任务

### 编排原则
1. 备份操作必须验证数据完整性
2. 涉及生产数据库的操作要谨慎，建议先压缩再传输
3. 关键步骤失败应立即停止，避免数据损坏
4. 完成后建议发送通知

### 安全约束
- 禁止在没有备份的情况下执行删除操作
- 敏感数据传输必须加密
- 导出文件应设置适当的访问权限

### 示例场景

**用户说**: "备份数据库"
**编排**: 导出 → 压缩 → 上传 → 通知

**用户说**: "只导出数据库，不要压缩"
**编排**: 只执行导出步骤
```
```

### 关键设计点

1. **MCP Tools 部分**: 明确限定工具范围，避免加载所有工具导致 token 爆炸
2. **Orchestration Guidelines**: 提供领域知识、最佳实践、安全约束，指导 LLM 做出正确的编排决策
3. **示例场景**: 帮助 LLM 理解如何根据不同需求生成不同的计划

## 工具注册与发现

### MCP 工具发现流程

1. **读取配置**: 从 `~/.orchestrator/mcp_servers.json` 读取 MCP 服务器列表
2. **连接服务器**: 使用 MCP Python SDK 连接每个服务器
3. **查询工具**: 调用 `tools/list` 获取工具列表和 schema
4. **构建索引**: 缓存工具信息到注册中心

```python
# 工具注册表结构
{
  "database/export": {
    "server": "database-mcp",
    "description": "导出数据库到文件",
    "parameters": {
      "database": {"type": "string", "required": true},
      "format": {"type": "string", "enum": ["sql", "json"]}
    },
    "tags": ["database", "export"]
  },
  "filesystem/compress": {...}
}
```

### Token 优化策略

**问题**: 如果加载所有 MCP 工具到 Prompt，token 会爆炸

**解决方案**: Skill 指定工具范围
- Skill 声明需要的工具（如 `database/*`, `filesystem/compress`）
- 系统只加载这些工具的定义到 Prompt
- 大幅减少 token 消耗，提高响应速度和准确性

## LLM 编排器

### Prompt 构造

```python
system_prompt = f"""
你是一个任务编排专家。

# 你的能力域
{skill.description}

# 可用工具
{filtered_tools_json}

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
      "output": "保存到上下文的变量名",
      "on_error": "stop|continue|retry",
      "retry_count": 3,
      "retry_delay": 5,
      "reasoning": "为什么需要这一步"
    }}
  ]
}}

{skill.orchestration_guidelines}
"""

user_prompt = f"用户需求：{user_input}"
```

### LLM 调用

- 使用 Claude API（Sonnet 或 Opus）
- 要求输出 JSON 格式
- 支持流式输出（可选，让用户看到思考过程）

### 计划验证

生成计划后，执行前验证：
1. 检查引用的工具是否在允许列表中
2. 检查参数是否符合工具的 schema
3. 检查上下文变量引用是否有效

## 执行引擎

### 串行执行流程

```python
class ExecutionEngine:
    async def execute(self, plan):
        for step in plan['steps']:
            # 1. 解析参数，替换上下文变量
            resolved_params = self.resolve_params(step['params'])

            # 2. 调用 MCP 工具
            try:
                result = await self.mcp.call_tool(
                    tool=step['tool'],
                    params=resolved_params
                )

                # 3. 保存结果到上下文
                if step.get('output'):
                    self.context.set(step['output'], result)

                # 4. 输出进度
                self.log_success(step, result)

            except Exception as e:
                # 5. 错误处理
                self.handle_error(step, e)
```

### 上下文管理

上下文是一个字典对象，存储步骤间传递的数据：

```python
# 步骤 1 保存
context.set("db_file", "/tmp/backup.sql")

# 步骤 2 引用
params = {"input": "${context.db_file}"}
# 解析后
params = {"input": "/tmp/backup.sql"}
```

### 变量引用语法

- 格式: `${context.变量名}`
- 支持嵌套: `${context.result.file_path}`
- 递归解析参数中的所有引用

## 错误处理

### 策略类型

由 LLM 在生成计划时决定每个步骤的错误策略：

1. **stop**: 失败立即停止整个流程（默认）
   - 适用于关键步骤（如数据库导出）

2. **continue**: 忽略错误，继续后续步骤
   - 适用于非关键步骤（如发送通知）

3. **retry**: 自动重试
   - 适用于网络请求、云服务调用等可能临时失败的操作
   - 可配置重试次数和延迟

### 智能错误决策

LLM 根据以下因素决定错误策略：
- 工具类型（数据库操作 vs 通知服务）
- 步骤重要性（核心流程 vs 辅助功能）
- 操作特性（幂等性、是否可重试）

### 错误恢复

- 保存执行状态和上下文到文件
- 支持 `orchestrator resume <execution-id>` 从失败点继续
- 提供错误详情和可能的解决建议

## CLI 设计

### 主要命令

```bash
# 执行任务
orchestrator run --skill <skill-name> "<自然语言需求>"

# 管理 Skills
orchestrator skills list              # 列出所有 skills
orchestrator skills show <name>       # 查看 skill 详情

# 管理工具
orchestrator tools list               # 列出所有已注册的 MCP 工具
orchestrator tools refresh            # 重新扫描 MCP 服务器

# 执行历史
orchestrator history                  # 查看执行历史
orchestrator resume <execution-id>    # 恢复失败的执行
```

### 交互示例

```bash
$ orchestrator run --skill database-ops "备份数据库并压缩"

🔍 加载 skill: database-ops
📦 加载 MCP 工具: 5 个工具
🤔 分析任务需求...

📋 生成执行计划:
  1. 导出数据库 (database/export)
     理由: 首先需要从数据库导出数据
  2. 压缩文件 (filesystem/compress)
     理由: 用户明确要求压缩

确认执行? [Y/n] y

⚙️  执行中...
✓ 步骤 1/2: 导出数据库 [完成] (3.2s)
  → context.db_file = /tmp/backup_20260113.sql
✓ 步骤 2/2: 压缩文件 [完成] (1.5s)
  → context.compressed = /tmp/backup_20260113.sql.gz

✅ 任务完成! 总耗时: 4.7s
```

### 配置文件

```
~/.orchestrator/
├── config.yaml              # 主配置（LLM API key 等）
├── mcp_servers.json         # MCP 服务器配置
├── skills/                  # 本地 skills 目录
│   ├── database-ops.md
│   └── file-processing.md
└── history/                 # 执行历史和状态
    └── <execution-id>.json
```

## 技术实现

### 项目结构

```
task-orchestrator/
├── orchestrator/
│   ├── __init__.py
│   ├── cli.py                 # CLI 入口 (Click/Typer)
│   ├── core/
│   │   ├── skill_loader.py    # Skill 解析器
│   │   ├── tool_registry.py   # 工具注册中心
│   │   ├── llm_planner.py     # LLM 编排器
│   │   ├── executor.py        # 执行引擎
│   │   └── context.py         # 上下文管理
│   ├── mcp/
│   │   ├── client.py          # MCP 客户端封装
│   │   └── discovery.py       # 工具发现
│   └── utils/
│       ├── config.py          # 配置管理
│       └── logger.py          # 日志输出
├── skills/                    # 内置 skills
│   ├── database-ops.md
│   └── file-processing.md
├── tests/
├── pyproject.toml             # Poetry 依赖管理
└── README.md
```

### 技术栈

**语言**: Python 3.10+

**核心依赖**:
```toml
[tool.poetry.dependencies]
python = "^3.10"
anthropic = "^0.18.0"          # Claude API
mcp = "^0.9.0"                 # MCP Python SDK
click = "^8.1.0"               # CLI 框架
pyyaml = "^6.0"                # YAML 解析
pydantic = "^2.0"              # 数据验证
rich = "^13.0"                 # 终端美化输出
```

**关键技术**:
- 异步处理: `asyncio` 处理 MCP 调用
- 配置管理: YAML + 环境变量
- 日志输出: `rich` 提供美观的终端输出
- 数据验证: `pydantic` 验证 schema

## 实现路线图

### 第一阶段：核心 MVP

实现基本的智能编排能力：

- [ ] Skill 解析器（读取 markdown 格式）
- [ ] MCP 工具发现和注册
- [ ] LLM 编排器（调用 Claude API 生成计划）
- [ ] 简单串行执行引擎
- [ ] 上下文管理（变量传递）
- [ ] 基础错误处理（stop/continue）
- [ ] CLI 命令（run, skills list, tools list）
- [ ] 2-3 个示例 skills

**预期产出**: 可运行的 MVP，支持基本的任务编排

### 第二阶段：增强功能

- [ ] 智能重试机制
- [ ] 执行历史和恢复
- [ ] 流式输出（实时看到 LLM 思考）
- [ ] 更丰富的日志和调试信息
- [ ] 配置验证和错误提示优化

### 第三阶段：高级编排

- [ ] 并行执行（LLM 判断哪些步骤可并行）
- [ ] 条件分支（if-else 逻辑）
- [ ] 循环迭代（处理列表数据）
- [ ] 子工作流调用

## 架构扩展性

### 执行器接口

当前设计预留了扩展能力：

```python
class Executor(ABC):
    @abstractmethod
    async def execute(self, plan): pass

# 当前实现
class SequentialExecutor(Executor): ...

# 未来扩展
class ParallelExecutor(Executor): ...
class ConditionalExecutor(Executor): ...
class DAGExecutor(Executor): ...
```

### 计划格式演进

```json
// 当前支持：简单串行
{
  "steps": [...]
}

// 未来可扩展：并行
{
  "type": "parallel",
  "branches": [
    {"steps": [...]},
    {"steps": [...]}
  ]
}

// 条件分支
{
  "type": "conditional",
  "condition": "${context.status} == 'success'",
  "then": {"steps": [...]},
  "else": {"steps": [...]}
}

// DAG 工作流
{
  "type": "dag",
  "nodes": [...],
  "edges": [...]
}
```

### LLM 能力演进

- **当前**: 生成串行计划
- **未来**:
  - 理解复杂依赖关系
  - 生成优化的并行执行图
  - 自适应错误恢复策略

## 风险与挑战

### 技术风险

1. **LLM 幻觉**: LLM 可能生成不存在的工具或错误的参数
   - 缓解：严格的计划验证，只允许使用已注册工具

2. **Token 成本**: 复杂场景可能需要大量 token
   - 缓解：Skill 限定工具范围，精简 Prompt

3. **MCP 工具质量**: 依赖第三方 MCP 工具的稳定性
   - 缓解：错误处理和重试机制

### 用户体验风险

1. **计划不符合预期**: LLM 理解偏差
   - 缓解：执行前显示计划，要求用户确认

2. **调试困难**: 黑盒 AI 决策
   - 缓解：显示 LLM 的推理过程（reasoning 字段）

## 成功指标

### MVP 阶段

- [ ] 成功执行 3 种不同类型的任务（数据库、文件、网络）
- [ ] LLM 生成计划的准确率 > 80%
- [ ] 平均执行时间 < 10s（不含工具实际执行时间）
- [ ] 用户反馈：易用性 ≥ 4/5

### 长期目标

- [ ] 支持 10+ 个 Skills
- [ ] 集成 50+ MCP 工具
- [ ] 社区贡献 Skills 数量 > 5
- [ ] 每月活跃用户 > 100

## 总结

智能任务编排系统通过结合大模型的语义理解能力和 MCP 的工具生态，提供了一种全新的任务自动化方式。关键创新点：

1. **自然语言驱动**: 降低使用门槛
2. **动态编排**: 灵活适应不同需求
3. **Skill 范围限定**: 控制复杂度和成本
4. **渐进式复杂度**: 从简单串行开始，逐步扩展

该系统设计保持了良好的扩展性，可以从 MVP 逐步演化为功能完整的任务编排平台。
