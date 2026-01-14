# 感知模块 Skill 支持设计文档

> 版本: 1.0.0
> 日期: 2026-01-14
> 状态: 设计中

## 1. 概述

### 1.1 背景

当前感知模块基于 **Scenario（场景）+ Slots（槽位）** 的模式工作，输出结构化的场景识别结果和参数。这种模式适合程序员使用，具有高度确定性和可控性。

为了支持与任务编排模块（orchestrator_module）的无缝对接，并提供更灵活的业务配置能力，需要在感知模块中增加 **Skill（技能）** 模式的支持。

### 1.2 设计目标

1. **双轨并行**：Scenario 模式和 Skill 模式共存，互不影响
2. **统一输出**：两种模式使用统一的输出协议，便于下游模块处理
3. **向后兼容**：现有 Scenario 模式的功能完全保留
4. **渐进迁移**：支持从 Scenario 模式逐步迁移到 Skill 模式

### 1.3 两种模式对比

| 维度 | Scenario 模式 | Skill 模式 |
|------|---------------|------------|
| 目标用户 | 程序员 | 业务人员 |
| 配置格式 | JSON Schema（精确定义） | YAML/Markdown（自然描述） |
| 参数定义 | Slots（槽位） | Information Requirements（信息需求） |
| 执行方式 | 预定义流程，模板映射 | LLM 动态编排 |
| 可预测性 | 高（完全确定） | 中（有一定变化） |
| 灵活性 | 低（固定流程） | 高（动态适应） |
| 适用场景 | 核心业务流程、高频场景 | 长尾需求、探索性功能 |

---

## 2. 架构设计

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Perception Module                                  │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                        Input Preprocessor                           │    │
│  │                        (共用预处理层)                                │    │
│  └───────────────────────────────┬─────────────────────────────────────┘    │
│                                  │                                          │
│                                  ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                        Context Loader                               │    │
│  │                        (共用上下文加载)                              │    │
│  └───────────────────────────────┬─────────────────────────────────────┘    │
│                                  │                                          │
│                                  ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                     Mode Router (模式路由)                          │    │
│  │                                                                      │    │
│  │   根据配置或请求参数决定使用哪种处理模式                              │    │
│  └──────────────┬────────────────────────────────────┬─────────────────┘    │
│                 │                                    │                      │
│                 ▼                                    ▼                      │
│  ┌──────────────────────────────┐    ┌──────────────────────────────┐      │
│  │    Scenario Pipeline         │    │      Skill Pipeline          │      │
│  │    (场景处理管道)             │    │      (技能处理管道)          │      │
│  │                              │    │                              │      │
│  │  ┌────────────────────────┐  │    │  ┌────────────────────────┐  │      │
│  │  │ Intent Recognition     │  │    │  │ Skill Matching         │  │      │
│  │  │ (意图识别)             │  │    │  │ (技能匹配)             │  │      │
│  │  └──────────┬─────────────┘  │    │  └──────────┬─────────────┘  │      │
│  │             ▼                │    │             ▼                │      │
│  │  ┌────────────────────────┐  │    │  ┌────────────────────────┐  │      │
│  │  │ Slot Extraction        │  │    │  │ Info Gathering         │  │      │
│  │  │ (槽位提取)             │  │    │  │ (信息收集)             │  │      │
│  │  └──────────┬─────────────┘  │    │  └──────────┬─────────────┘  │      │
│  │             ▼                │    │             ▼                │      │
│  │  ┌────────────────────────┐  │    │  ┌────────────────────────┐  │      │
│  │  │ Entity Linking         │  │    │  │ Entity Linking         │  │      │
│  │  │ (实体链接)             │  │    │  │ (实体链接)             │  │      │
│  │  └──────────┬─────────────┘  │    │  └──────────┬─────────────┘  │      │
│  │             ▼                │    │             ▼                │      │
│  │  ┌────────────────────────┐  │    │  ┌────────────────────────┐  │      │
│  │  │ Validation             │  │    │  │ Requirement Check      │  │      │
│  │  │ (业务规则校验)          │  │    │  │ (需求完整性检查)        │  │      │
│  │  └────────────────────────┘  │    │  └────────────────────────┘  │      │
│  └──────────────┬───────────────┘    └──────────────┬───────────────┘      │
│                 │                                    │                      │
│                 ▼                                    ▼                      │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    Unified Output Builder                           │    │
│  │                    (统一输出构建器)                                  │    │
│  └───────────────────────────────┬─────────────────────────────────────┘    │
│                                  │                                          │
│                                  ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    PerceptionResponse                               │    │
│  │                    (统一输出协议)                                    │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 模式路由策略

模式路由器根据以下条件决定处理模式：

1. **请求级指定**：PerceptionRequest 中显式指定 `mode: "scenario" | "skill"`
2. **配置级默认**：全局配置中设置默认模式
3. **智能判断**：根据输入特征自动选择（可选，未来扩展）

```python
class ModeRouter:
    def route(self, request: PerceptionRequest, config: Config) -> ProcessingMode:
        # 1. 请求级显式指定
        if request.mode:
            return request.mode

        # 2. 配置级默认
        return config.get("perception.default_mode", ProcessingMode.SCENARIO)
```

---

## 3. 数据模型设计

### 3.1 复用 orchestrator_module 的 Skill 模型

orchestrator_module 中已定义的 Skill 核心模型（**保持不变，直接复用**）：

```python
# orchestrator_module/orchestrator/core/models.py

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
```

Skill 配置文件格式（Markdown）：

```markdown
# Skill 名称

描述文本

## Metadata

```yaml
name: skill-name
version: 1.0.0
author: author-name
description: Skill 描述
```

## MCP Tools

```yaml
tools:
  - server/tool1
  - server/tool2
```

## Orchestration Guidelines

编排指导文本...
```

### 3.2 感知模块扩展模型

感知模块需要扩展 Skill，增加**识别层**所需的信息：

```python
# perception_module/models/skill.py

from typing import Optional, Any, Literal, List
from pydantic import BaseModel, Field

# 复用 orchestrator_module 的模型
# from orchestrator_module.orchestrator.core.models import SkillMetadata, SkillConfig


class InformationSource(BaseModel):
    """信息来源配置"""
    type: Literal["user_input", "context_history", "user_profile", "knowledge_graph", "default"]
    priority: int = Field(1, description="优先级，数字越小优先级越高")


class InformationRequirement(BaseModel):
    """信息需求定义

    Skill 执行所需的信息，感知模块负责收集这些信息。
    """
    name: str = Field(..., description="信息名称")
    description: Optional[str] = Field(None, description="信息描述")
    type: str = Field(..., description="信息类型: string, number, entity:xxx, list[entity:xxx] 等")
    required: bool = Field(False, description="是否必需")

    # 信息收集配置
    sources: List[InformationSource] = Field(
        default_factory=lambda: [InformationSource(type="user_input", priority=1)],
        description="信息来源优先级列表"
    )
    entity_linking: bool = Field(False, description="是否需要实体链接")

    # 默认值
    default_value: Optional[Any] = Field(None, description="默认值")

    # 澄清配置
    clarification_prompt: Optional[str] = Field(None, description="缺失时的澄清话术")


class SkillTrigger(BaseModel):
    """技能触发条件

    感知模块用于识别用户输入应该匹配哪个 Skill。
    """
    keywords: List[str] = Field(default_factory=list, description="触发关键词")
    examples: List[str] = Field(default_factory=list, description="示例输入")


class PerceptionSkillConfig(BaseModel):
    """感知层 Skill 扩展配置

    扩展 orchestrator_module 的 SkillConfig，增加识别层需要的信息。
    感知模块加载 Skill 时使用此模型。
    """
    # === 基础信息（与 SkillConfig 兼容） ===
    skill_id: str = Field(..., description="Skill 唯一标识")
    metadata: "SkillMetadata" = Field(..., description="元数据")
    tools: List[str] = Field(default_factory=list, description="可用的 MCP 工具列表")
    orchestration_guidelines: str = Field("", description="编排指导原则")

    # === 感知层扩展 ===
    enabled: bool = Field(True, description="是否启用")
    triggers: SkillTrigger = Field(default_factory=SkillTrigger, description="触发条件")
    information_requirements: List[InformationRequirement] = Field(
        default_factory=list,
        description="信息需求列表"
    )

    def to_skill_config(self) -> "SkillConfig":
        """转换为 orchestrator_module 的 SkillConfig

        感知模块处理完成后，输出给编排模块使用。
        """
        from orchestrator_module.orchestrator.core.models import SkillConfig, SkillMetadata
        return SkillConfig(
            metadata=self.metadata,
            tools=self.tools,
            orchestration_guidelines=self.orchestration_guidelines
        )

    def get_requirement(self, name: str) -> Optional[InformationRequirement]:
        """获取信息需求定义"""
        for req in self.information_requirements:
            if req.name == name:
                return req
        return None

    def get_required_requirements(self) -> List[InformationRequirement]:
        """获取所有必需的信息需求"""
        return [req for req in self.information_requirements if req.required]


# 为了兼容，也可以从 orchestrator_module 导入
# 但感知模块内部定义一份，避免强依赖
class SkillMetadata(BaseModel):
    """Skill 元数据（与 orchestrator_module 保持一致）"""
    name: str = Field(..., description="Skill 名称")
    version: str = Field(..., description="版本号")
    author: str = Field(..., description="作者")
    description: str = Field(..., description="描述")
```

### 3.3 模型关系图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        orchestrator_module                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │  SkillConfig                                                        │    │
│  │  ├── metadata: SkillMetadata                                        │    │
│  │  │     ├── name                                                     │    │
│  │  │     ├── version                                                  │    │
│  │  │     ├── author                                                   │    │
│  │  │     └── description                                              │    │
│  │  ├── tools: List[str]                                               │    │
│  │  └── orchestration_guidelines: str                                  │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    ▲
                                    │ 兼容/转换
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│                         perception_module                                    │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │  PerceptionSkillConfig（扩展）                                       │    │
│  │  ├── skill_id: str                      # 新增                      │    │
│  │  ├── enabled: bool                      # 新增                      │    │
│  │  ├── metadata: SkillMetadata            # 复用                      │    │
│  │  ├── tools: List[str]                   # 复用                      │    │
│  │  ├── orchestration_guidelines: str      # 复用                      │    │
│  │  │                                                                   │    │
│  │  ├── triggers: SkillTrigger             # 新增（识别层）            │    │
│  │  │     ├── keywords                                                 │    │
│  │  │     └── examples                                                 │    │
│  │  │                                                                   │    │
│  │  └── information_requirements: List[InformationRequirement]  # 新增 │    │
│  │        ├── name                                                     │    │
│  │        ├── type                                                     │    │
│  │        ├── required                                                 │    │
│  │        ├── sources                                                  │    │
│  │        ├── entity_linking                                           │    │
│  │        └── clarification_prompt                                     │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.4 Skill 配置文件格式

Skill 配置使用 **Markdown 格式**（与 orchestrator_module 保持一致），存放在 `config/skills/` 目录下。

感知模块在原有格式基础上，增加 `## Triggers` 和 `## Information Requirements` 两个章节。

```markdown
# 商品对比

对比多款产品的参数、性能、价格等信息

## Metadata

```yaml
name: product-comparison
version: 1.0.0
author: product_team
description: 对比多款产品的参数、性能、价格等信息
```

## MCP Tools

```yaml
tools:
  - product/get_specs
  - product/compare
  - product/get_reviews
```

## Orchestration Guidelines

你是商品对比专家，负责帮助用户对比不同产品。

### 编排原则
1. 先使用 product/get_specs 获取每个产品的规格信息
2. 使用 product/compare 生成对比结果
3. 如果用户需要评价信息，调用 product/get_reviews

### 结果呈现
- 如果用户有价格偏好，突出价格对比
- 使用表格形式展示对比结果
- 给出明确的推荐建议

## Triggers

```yaml
keywords:
  - 对比
  - 比较
  - 哪个好
  - 区别
  - 差异
  - vs
examples:
  - "华为 X7 和小米14哪个好"
  - "帮我对比一下iPhone 15和iPhone 15 Pro"
  - "vivo X100和OPPO Find X7有什么区别"
```

## Information Requirements

```yaml
requirements:
  - name: product_ids
    description: 需要对比的产品实体ID列表
    type: "list[entity:product]"
    required: true
    sources:
      - type: user_input
        priority: 1
      - type: context_history
        priority: 2
    entity_linking: true
    clarification_prompt: "请问您想对比哪些产品？"

  - name: dimensions
    description: 对比维度
    type: "list[string]"
    required: false
    default_value:
      - all
    sources:
      - type: user_input
        priority: 1

  - name: user_preferences
    description: 用户偏好
    type: object
    required: false
    sources:
      - type: user_profile
        priority: 1
```
```

### 3.5 配置文件兼容性

| 章节 | orchestrator_module | perception_module | 说明 |
|------|---------------------|-------------------|------|
| ## Metadata | ✅ 必需 | ✅ 必需 | 完全兼容 |
| ## MCP Tools | ✅ 必需 | ✅ 必需 | 完全兼容 |
| ## Orchestration Guidelines | ✅ 必需 | ✅ 必需 | 完全兼容 |
| ## Triggers | ❌ 不需要 | ✅ 必需 | 感知层扩展 |
| ## Information Requirements | ❌ 不需要 | ✅ 可选 | 感知层扩展 |

**加载策略**：
- orchestrator_module 加载时忽略 `Triggers` 和 `Information Requirements` 章节
- perception_module 加载完整配置，包含所有章节

### 3.6 统一输出协议

扩展现有的 `PerceptionResponse`，支持两种模式的输出：

```python
# models/perception.py (扩展)

from typing import Literal, Optional, Any
from pydantic import BaseModel, Field


class ParameterSource(BaseModel):
    """参数来源信息"""
    source: Literal["user_input", "context_history", "user_profile", "knowledge_graph", "default"]
    confidence: float = Field(..., description="置信度")
    original_text: Optional[str] = Field(None, description="原始文本")
    entity_id: Optional[str] = Field(None, description="链接到的实体ID")


class RequirementStatus(BaseModel):
    """信息需求满足状态"""
    name: str = Field(..., description="需求名称")
    satisfied: bool = Field(..., description="是否满足")
    value: Optional[Any] = Field(None, description="收集到的值")
    source: Optional[ParameterSource] = Field(None, description="来源信息")
    missing_reason: Optional[str] = Field(None, description="缺失原因")


class ExecutionHint(BaseModel):
    """执行提示（Skill 模式特有）"""
    tools: list[str] = Field(..., description="可用的 MCP 工具")
    guidelines: Optional[str] = Field(None, description="编排指导")


class ExecutionTemplate(BaseModel):
    """执行模板（Scenario 模式特有）"""
    steps: list[dict] = Field(..., description="预定义的执行步骤")


class PerceptionOutput(BaseModel):
    """感知模块统一输出（新增）"""

    # 模式标识
    mode: Literal["scenario", "skill"] = Field(..., description="处理模式")

    # 标识符
    id: str = Field(..., description="scenario_id 或 skill_id")
    name: str = Field(..., description="场景或技能名称")

    # 统一的参数格式
    parameters: dict[str, Any] = Field(default_factory=dict, description="收集到的参数")

    # 参数来源追踪
    parameter_sources: dict[str, ParameterSource] = Field(
        default_factory=dict, description="参数来源信息"
    )

    # Scenario 模式特有
    execution_template: Optional[ExecutionTemplate] = Field(
        None, description="预定义的执行模板"
    )

    # Skill 模式特有
    requirements_status: Optional[dict[str, RequirementStatus]] = Field(
        None, description="信息需求满足情况"
    )
    execution_hint: Optional[ExecutionHint] = Field(
        None, description="执行提示"
    )


# 扩展 PerceptionResponse
class PerceptionResponse(BaseModel):
    """感知输出响应（扩展）"""
    request_id: str
    session_id: str
    user_id: str
    timestamp: datetime

    status: PerceptionStatus

    # 新增：统一输出
    output: Optional[PerceptionOutput] = Field(None, description="统一输出")

    # 保留原有字段（向后兼容）
    execution_plan: list[ExecutionScenario] = Field(default_factory=list)

    clarification_msg: Optional[str] = None
    clarification_context: Optional[ClarificationContext] = None
    context_snapshot: Optional[ContextSnapshot] = None
    trace: TraceInfo
    errors: list[ErrorInfo] = Field(default_factory=list)
    warnings: list[WarningInfo] = Field(default_factory=list)
```

---

## 4. 处理流程设计

### 4.1 Skill Pipeline 处理流程

```
用户输入: "华为X7和小米14哪个好"
        │
        ▼
┌───────────────────────────────────────────────────────────────┐
│  Step 1: Skill Matching (技能匹配)                            │
│  ─────────────────────────────────                            │
│  遍历所有启用的 Skill，根据 triggers 进行匹配                  │
│                                                               │
│  匹配方式:                                                    │
│  1. 关键词匹配: "哪个好" 命中 product_comparison              │
│  2. 示例相似度: 与 examples 计算语义相似度                    │
│  3. LLM 辅助: 调用 LLM 进行意图-技能映射（可选）              │
│                                                               │
│  输出: skill_id = "product_comparison", confidence = 0.92    │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│  Step 2: Information Gathering (信息收集)                     │
│  ─────────────────────────────────────                        │
│  遍历 information_requirements，按优先级从各来源收集信息       │
│                                                               │
│  [product_ids] required=true, entity_linking=true             │
│    → sources[0]: user_input                                   │
│      → 从输入提取: ["华为X7", "小米14"]                       │
│      → 实体链接: ["HUAWEI_X7_ID", "XIAOMI_14_ID"]            │
│    → ✅ 满足                                                  │
│                                                               │
│  [dimensions] required=false, default_strategy=infer          │
│    → sources[0]: user_input                                   │
│      → 从输入提取: 未明确指定                                 │
│    → 使用默认值: ["all"]                                      │
│    → ✅ 满足                                                  │
│                                                               │
│  [user_preferences] auto_inject=true                          │
│    → sources[0]: user_profile                                 │
│      → 从用户画像获取: {price_sensitive: true}               │
│    → ✅ 自动注入                                              │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│  Step 3: Entity Linking (实体链接)                            │
│  ───────────────────────────────                              │
│  对需要实体链接的信息进行知识图谱对齐                          │
│                                                               │
│  "华为X7" → 查询 Neo4j → HUAWEI_X7_ID (confidence: 0.95)     │
│  "小米14" → 查询 Neo4j → XIAOMI_14_ID (confidence: 0.98)     │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│  Step 4: Requirement Check (需求完整性检查)                   │
│  ───────────────────────────────────────                      │
│  检查所有 required=true 的信息需求是否满足                     │
│                                                               │
│  ✅ product_ids: 已收集 2 个，满足 min_count=2               │
│  ✅ dimensions: 使用默认值                                    │
│  ✅ user_preferences: 自动注入                                │
│                                                               │
│  如果有未满足的必需信息 → 进入澄清流程                        │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│  Step 5: Constraint Validation (约束校验)                     │
│  ────────────────────────────────────                         │
│  执行 constraints 中定义的规则                                 │
│                                                               │
│  ✅ len(product_ids) >= 2  → 2 >= 2                          │
│  ✅ all_same_category(product_ids) → 都是手机                │
└───────────────────────────────┬───────────────────────────────┘
                                │
                                ▼
┌───────────────────────────────────────────────────────────────┐
│  Step 6: Build Output (构建输出)                              │
│  ───────────────────────────                                  │
│  构建统一的 PerceptionOutput                                  │
│                                                               │
│  {                                                            │
│    mode: "skill",                                             │
│    id: "product_comparison",                                  │
│    name: "商品对比",                                          │
│    parameters: {                                              │
│      product_ids: ["HUAWEI_X7_ID", "XIAOMI_14_ID"],          │
│      dimensions: ["all"],                                     │
│      user_preferences: {price_sensitive: true}               │
│    },                                                         │
│    execution_hint: {                                          │
│      tools: ["product/get_specs", "product/compare", ...],   │
│      guidelines: "你是商品对比专家..."                        │
│    }                                                          │
│  }                                                            │
└───────────────────────────────────────────────────────────────┘
```

### 4.2 信息收集策略

```python
class InformationGatherer:
    """信息收集器"""

    async def gather(
        self,
        skill: SkillSchema,
        user_input: str,
        blackboard: Blackboard,
        user_profile: UserProfile
    ) -> dict[str, RequirementStatus]:
        """收集技能所需的所有信息"""
        results = {}

        for req in skill.information_requirements:
            status = await self._gather_requirement(
                req, user_input, blackboard, user_profile
            )
            results[req.name] = status

        return results

    async def _gather_requirement(
        self,
        req: InformationRequirement,
        user_input: str,
        blackboard: Blackboard,
        user_profile: UserProfile
    ) -> RequirementStatus:
        """按优先级从各来源收集单个信息"""

        # 按优先级排序来源
        sorted_sources = sorted(req.sources, key=lambda s: s.priority)

        for source in sorted_sources:
            value, confidence = await self._extract_from_source(
                source.type, req, user_input, blackboard, user_profile
            )

            if value is not None:
                # 如果需要实体链接
                if req.entity_linking:
                    value, confidence = await self._link_entity(value, req.type)

                return RequirementStatus(
                    name=req.name,
                    satisfied=True,
                    value=value,
                    source=ParameterSource(
                        source=source.type,
                        confidence=confidence
                    )
                )

        # 尝试默认值策略
        if req.default_strategy:
            value = self._apply_default_strategy(req, user_profile)
            if value is not None:
                return RequirementStatus(
                    name=req.name,
                    satisfied=True,
                    value=value,
                    source=ParameterSource(source="default", confidence=1.0)
                )

        # 信息缺失
        return RequirementStatus(
            name=req.name,
            satisfied=False,
            missing_reason=f"无法从任何来源获取 {req.name}"
        )
```

---

## 5. 目录结构

```
perception_module/
├── config/
│   ├── scenarios/           # Scenario 配置（保留）
│   │   ├── product_comparison.json
│   │   └── ...
│   ├── skills/              # Skill 配置（新增）
│   │   ├── product_comparison.yaml
│   │   └── ...
│   └── config.yaml          # 主配置文件
│
├── models/
│   ├── __init__.py
│   ├── common.py
│   ├── scenario.py          # Scenario 模型（保留）
│   ├── skill.py             # Skill 模型（新增）
│   └── perception.py        # 输出模型（扩展）
│
├── processors/
│   ├── __init__.py
│   ├── nlu.py               # Scenario NLU（保留）
│   ├── skill_matcher.py     # Skill 匹配器（新增）
│   ├── info_gatherer.py     # 信息收集器（新增）
│   └── ...
│
├── core/
│   ├── __init__.py
│   ├── config.py
│   ├── pipeline.py          # Scenario Pipeline（保留）
│   ├── skill_pipeline.py    # Skill Pipeline（新增）
│   └── unified_pipeline.py  # 统一入口（新增）
│
└── docs/
    └── design/
        └── skill-support-design.md  # 本文档
```

---

## 6. 实现计划

### Phase 1: 基础模型与配置（优先级：高）

| 任务 | 描述 | 预计工作量 |
|------|------|-----------|
| 1.1 | 定义 Skill 数据模型 (`models/skill.py`) | 中 |
| 1.2 | 实现 Skill 配置加载器 | 小 |
| 1.3 | 扩展 PerceptionResponse 输出协议 | 小 |
| 1.4 | 创建示例 Skill 配置文件 | 小 |

### Phase 2: Skill Pipeline 核心功能（优先级：高）

| 任务 | 描述 | 预计工作量 |
|------|------|-----------|
| 2.1 | 实现 SkillMatcher（技能匹配器） | 中 |
| 2.2 | 实现 InformationGatherer（信息收集器） | 大 |
| 2.3 | 复用现有 EntityLinker | 小 |
| 2.4 | 实现 RequirementChecker（需求检查器） | 中 |
| 2.5 | 实现 SkillPipeline 主流程 | 中 |

### Phase 3: 统一入口与路由（优先级：中）

| 任务 | 描述 | 预计工作量 |
|------|------|-----------|
| 3.1 | 实现 ModeRouter（模式路由器） | 小 |
| 3.2 | 实现 UnifiedPipeline（统一入口） | 中 |
| 3.3 | 扩展 PerceptionRequest 支持模式指定 | 小 |

### Phase 4: 测试与文档（优先级：中）

| 任务 | 描述 | 预计工作量 |
|------|------|-----------|
| 4.1 | 单元测试 | 中 |
| 4.2 | 集成测试 | 中 |
| 4.3 | 使用文档 | 小 |

---

## 7. API 示例

### 7.1 Scenario 模式（保持现有用法）

```python
from perception_module import PerceptionPipeline, PerceptionRequest

pipeline = PerceptionPipeline()

request = PerceptionRequest(
    request_id="req-001",
    session_id="session-001",
    user_id="user-001",
    input=InputInfo(content=InputContent(text="华为X7多少钱"))
)

response = pipeline.process(request)

# 输出（保持兼容）
print(response.execution_plan)  # [ExecutionScenario(...)]
```

### 7.2 Skill 模式（新增用法）

```python
from perception_module import UnifiedPipeline, PerceptionRequest, ProcessingMode

pipeline = UnifiedPipeline()

request = PerceptionRequest(
    request_id="req-002",
    session_id="session-001",
    user_id="user-001",
    mode=ProcessingMode.SKILL,  # 显式指定 Skill 模式
    input=InputInfo(content=InputContent(text="华为X7和小米14哪个好"))
)

response = pipeline.process(request)

# 新的统一输出
print(response.output.mode)        # "skill"
print(response.output.id)          # "product_comparison"
print(response.output.parameters)  # {"product_ids": [...], "dimensions": [...]}
print(response.output.execution_hint.tools)  # ["product/get_specs", ...]
```

### 7.3 编排模块对接

```python
# orchestrator_module 中的使用方式

from orchestrator import TaskOrchestrator

orchestrator = TaskOrchestrator()

# 接收感知模块的输出
perception_output = response.output

if perception_output.mode == "skill":
    # Skill 模式：使用 LLM 动态编排
    result = await orchestrator.execute_skill(
        skill_id=perception_output.id,
        parameters=perception_output.parameters,
        tools=perception_output.execution_hint.tools,
        guidelines=perception_output.execution_hint.guidelines
    )
elif perception_output.mode == "scenario":
    # Scenario 模式：使用预定义模板
    result = await orchestrator.execute_scenario(
        template=perception_output.execution_template,
        parameters=perception_output.parameters
    )
```

---

## 8. 配置说明

### 8.1 主配置文件扩展

```yaml
# config/config.yaml

perception:
  # 默认处理模式
  default_mode: scenario  # scenario | skill

  # Scenario 配置
  scenario:
    config_dir: config/scenarios
    confidence_threshold: 0.7

  # Skill 配置（新增）
  skill:
    config_dir: config/skills
    confidence_threshold: 0.7
    enable_llm_matching: true  # 是否启用 LLM 辅助匹配

# ... 其他配置
```

---

## 9. 迁移指南

### 9.1 从 Scenario 迁移到 Skill

对于希望将现有 Scenario 迁移到 Skill 模式的场景，可以参考以下对应关系：

| Scenario 字段 | Skill 字段 | 说明 |
|---------------|------------|------|
| scenario_id | skill_id | 直接对应 |
| keywords + examples | triggers | 合并为触发条件 |
| slots | information_requirements | 槽位 → 信息需求 |
| business_rules | constraints | 规则格式调整 |
| (无) | tools | 新增 MCP 工具配置 |
| (无) | orchestration_guidelines | 新增编排指导 |

### 9.2 渐进式迁移策略

1. **阶段一**：保持所有场景使用 Scenario 模式
2. **阶段二**：选择低风险场景，创建对应的 Skill 配置，AB 测试
3. **阶段三**：逐步将更多场景迁移到 Skill 模式
4. **阶段四**：核心场景可继续使用 Scenario 模式，保证稳定性

---

## 10. 附录

### 10.1 类型系统

信息需求支持的类型：

| 类型 | 示例 | 说明 |
|------|------|------|
| string | "华为X7" | 字符串 |
| number | 3999 | 数值 |
| boolean | true | 布尔值 |
| enum | "price" | 枚举值 |
| list[T] | ["a", "b"] | 列表 |
| object | {...} | 对象 |
| entity:xxx | "HUAWEI_X7_ID" | 需要实体链接的类型 |
| list[entity:xxx] | [...] | 实体列表 |

### 10.2 默认值策略

| 策略 | 说明 |
|------|------|
| fixed | 使用 default_value 指定的固定值 |
| infer | 尝试从上下文推断，失败则用 default_value |
| profile | 从用户画像中获取 |
