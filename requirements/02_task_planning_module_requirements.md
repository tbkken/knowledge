# AI中台能力 - 任务规划模块需求文档

## 文档信息

| 项目 | 内容 |
|------|------|
| 文档名称 | 任务规划模块（Task Planning Layer）需求规格说明书 |
| 文档版本 | v1.0 |
| 创建日期 | 2026-01-13 |
| 文档状态 | 待评审 |
| 密级 | 内部 |

## 修订历史

| 版本 | 日期 | 修订人 | 修订说明 |
|------|------|--------|----------|
| v0.1 | 2026-01-13 | 产品团队 | 初始版本 |
| v1.0 | 2026-01-13 | 产品团队 | 完整需求定稿 |

---

## 目录

1. [概述](#1-概述)
2. [功能需求](#2-功能需求)
3. [非功能需求](#3-非功能需求)
4. [数据模型](#4-数据模型)
5. [接口定义](#5-接口定义)
6. [异常处理](#6-异常处理)
7. [测试要点](#7-测试要点)
8. [验收标准](#8-验收标准)
9. [附录](#9-附录)

---

## 1. 概述

### 1.1 模块定位

任务规划模块是AI中台能力的第二阶段模块，负责将感知输入模块输出的结构化场景请求转换为可执行的任务序列，为后续的**任务执行模块**提供完整的执行计划。

### 1.2 核心价值

- **智能编排**：自动识别场景间的依赖关系，优化执行顺序
- **能力召回**：精准匹配API、工具、Agent等执行资源
- **鲁棒设计**：提供完整的降级、重试、容错策略
- **动态调整**：支持运行时根据执行反馈调整计划

### 1.3 设计目标

| 目标 | 说明 |
|------|------|
| **高精度召回** | API/工具/Agent召回Top-3准确率 ≥ 90% |
| **智能编排** | 自动识别依赖关系，生成最优执行顺序 |
| **完整降级** | 每个任务配置降级方案，确保系统可用性 |
| **动态调整** | 支持运行时调整计划，应对执行异常 |
| **高性能** | P95延迟 < 200ms（单场景），< 500ms（多场景） |

### 1.4 技术边界

| 范围 | 说明 |
|------|------|
| **输入来源** | 接收感知输入模块的PerceptionResponse |
| **执行模式** | 全串行模式，所有场景按顺序规划和执行 |
| **调整能力** | 支持动态调整，但不支持计划回滚 |
| **知识检索** | 作为外部服务调用，不包含在本模块内 |
| **工具调用** | 通过MCP网关统一封装，所有API和工具以MCP Tool形式提供 |
| **Agent通信** | 使用A2A（Agent-to-Agent）协议进行Agent间通信 |

---

## 2. 功能需求

### 2.1 输入验证与预处理（REQ-TP-01）

#### 2.1.1 输入完整性验证（REQ-TP-01-01）

**优先级**：P0（必须）

**功能描述**：
验证感知输入模块输出的完整性和有效性。

**需求细则**：

| 编号 | 验证项 | 验证规则 | 错误码 |
|------|--------|----------|--------|
| 1 | 状态检查 | status必须为READY | 4001 |
| 2 | 场景列表 | execution_plan不为空 | 4002 |
| 3 | 必填槽位 | 所有required槽位已填充 | 4003 |
| 4 | 槽位类型 | 槽位值类型与Schema定义一致 | 4004 |
| 5 | 会话有效性 | session_id有效且未过期 | 4005 |

**处理流程**：
```
接收PerceptionResponse
  ↓
验证status=READY
  ↓
验证execution_plan非空
  ↓
遍历每个场景，验证槽位完整性
  ↓
验证通过 → 进入规划流程
验证失败 → 返回错误
```

#### 2.1.2 上下文装载（REQ-TP-01-02）

**优先级**：P0（必须）

**功能描述**：
加载会话上下文和全局看板，为规划提供必要的上下文信息。

**需求细则**：
1. 从Redis加载Blackboard（会话状态）
2. 提取上下文实体和历史对话
3. 加载用户画像（如需）
4. 构建规划上下文对象（PlanningContext）

**PlanningContext 数据结构**：

```json
{
  "request_id": "req_20260109_1234567890",
  "session_id": "sess_001",
  "user_id": "user_12345",
  "timestamp": "2026-01-13T10:30:00Z",

  "perception_output": {
    "execution_plan": [...],
    "context_snapshot": {...}
  },

  "blackboard": {
    "entities": {...},
    "active_scenarios": [...]
  },

  "user_profile": {
    "preferences": {...}
  }
}
```

#### 2.1.3 场景列表提取（REQ-TP-01-03）

**优先级**：P0（必须）

**功能描述**：
从PerceptionResponse中提取场景列表和槽位信息。

**需求细则**：
1. 解析execution_plan，提取所有场景
2. 按照sequence排序
3. 提取每个场景的槽位及来源
4. 构建场景上下文对象（ScenarioContext）

**ScenarioContext 数据结构**：

```json
{
  "scenario_id": "product_spec_query",
  "scenario_name": "商品参数查询",
  "sequence": 1,
  "priority": 10,
  "slots": {
    "product_model": "HUAWEI_Mate_X7_PRO",
    "attribute": "screen_specs"
  },
  "slot_sources": {
    "product_model": {
      "source": "user_input",
      "confidence": 0.95,
      "original_text": "华为 X7"
    }
  }
}
```

---

### 2.2 全局规划（REQ-TP-02）

#### 2.2.1 场景编排与排序（REQ-TP-02-01）

**优先级**：P0（必须）

**功能描述**：
确定多个场景的执行顺序，优化执行效率。

**示例场景**：
```
用户输入："我想了解华为 X7 的参数和价格，看看有什么优惠，还有哪里有货"

识别出的场景：
1. product_spec_query（商品参数查询）
2. phone_price_comparison（手机比价）
3. promotion_query（促销活动查询）
4. stock_query（库存查询）
```

**需求细则**：

**排序规则**：

| 优先级 | 排序依据 | 说明 |
|--------|----------|------|
| 1 | 依赖关系 | 被依赖的场景优先执行 |
| 2 | 优先级字段 | priority值越高越优先 |
| 3 | sequence字段 | sequence值越小越优先 |
| 4 | 用户意图顺序 | 按照用户表达的顺序 |

**场景依赖识别**：
- 显式依赖：场景B的槽位需要场景A的输出
- 隐式依赖：场景B的知识检索依赖场景A的结果
- 循环依赖检测：防止A依赖B，B又依赖A的情况

**示例**：
```
场景1：查询商品参数（product_spec_query）
场景2：价格比较（phone_price_comparison）
依赖关系：场景2依赖场景1的product_id
排序结果：场景1 → 场景2
```

#### 2.2.2 依赖关系分析（REQ-TP-02-02）

**优先级**：P0（必须）

**功能描述**：
识别场景间的依赖关系，构建依赖图。

**需求细则**：

**依赖类型**：

| 依赖类型 | 说明 | 示例 |
|----------|------|------|
| 数据依赖 | 场景B需要场景A的输出数据 | 比价依赖商品查询的product_id |
| 知识依赖 | 场景B需要场景A提供的知识 | 推荐依赖用户偏好分析 |
| 状态依赖 | 场景B需要场景A完成某状态 | 支付依赖订单创建 |

**依赖分析流程**：
```
遍历所有场景
  ↓
分析每个场景的输入需求
  ↓
检查是否有其他场景可提供该输入
  ↓
构建依赖关系 (A → B)
  ↓
检测循环依赖
  ↓
拓扑排序生成执行顺序
```

**依赖关系数据结构**：

```json
{
  "scenario_id": "phone_price_comparison",
  "depends_on": [
    {
      "scenario_id": "product_spec_query",
      "dependency_type": "data",
      "required_output": "product_id",
      "target_slot": "product_model"
    }
  ]
}
```

#### 2.2.3 公共任务识别（REQ-TP-02-03）

**优先级**：P1（重要）

**功能描述**：
识别多个场景间可复用的公共任务，避免重复执行。

**需求细则**：

**公共任务识别规则**：
1. 相同的API调用（endpoint、method、params相同）
2. 相同的工具调用（tool_id、params相同）
3. 相同的知识检索（query、filters相同）

**复用策略**：
- 第一次执行时缓存结果
- 后续场景直接使用缓存结果
- 缓存有效期：当前会话内

**示例**：
```
用户输入："我想了解华为 X7 的参数和价格，看看有什么优惠，还有哪里有货"

识别出的4个场景都需要相同的商品基本信息：
- 场景1（参数查询）: 需要 product_id, product_name
- 场景2（比价）: 需要 product_id, product_name
- 场景3（优惠查询）: 需要 product_id, product_name
- 场景4（库存查询）: 需要 product_id, product_name

公共任务识别：
- Task 0（公共任务）: 调用MCP工具 get_product_basic_info
  - 输入：product_model="华为 X7"
  - 输出：product_id, product_name, brand, category

优化结果：
- Task 0 执行一次，结果缓存
- 场景1-4的任务都复用Task 0的输出
```

#### 2.2.4 思维拓展（REQ-TP-02-04）

**优先级**：P2（可选）

**功能描述**：
使用ToT（Tree of Thoughts）和GoT（Graph of Thoughts）拓展思维空间，探索多种执行路径。

**需求细则**：
1. **ToT模式**：为每个场景生成多个候选执行方案
2. **GoT模式**：探索场景间的多种组合路径
3. **评分机制**：基于成功率、延迟、成本等维度评分
4. **路径选择**：选择综合得分最高的路径

**配置要求**：
- 默认关闭，可通过配置启用
- 仅在高优先级场景或复杂场景启用
- 限制搜索深度和广度，避免性能问题

#### 2.2.5 闭环反馈机制（REQ-TP-02-05）

**优先级**：P1（重要）

**功能描述**：
收集执行反馈，用于优化后续规划。

**需求细则**：
1. 记录每个任务的执行结果（成功/失败/超时）
2. 记录执行延迟和资源消耗
3. 用户反馈（点赞/点踩）
4. 将反馈数据用于：
   - 优化召回排序
   - 调整API权重
   - 改进降级策略

---

### 2.3 单点规划 - MCP工具召回（REQ-TP-03）

**说明**：所有API和工具都通过MCP网关统一封装为MCP Tool，本模块负责召回合适的MCP Tool来完成场景任务。

#### 2.3.1 MCP工具元数据管理（REQ-TP-03-01）

**优先级**：P0（必须）

**功能描述**：
管理MCP工具注册中心，维护MCP工具元数据。

**需求细则**：

**MCP工具的来源**：
1. **OpenAPI封装**：通过MCP网关将OpenAPI（RESTful API）封装为MCP Tool
2. **自定义工具**：业务自定义的处理工具（如数据处理、计算工具）
3. **系统工具**：系统内置工具（如文件操作、格式转换）
4. **第三方MCP工具**：标准MCP协议的第三方工具

**MCP Tool Metadata 数据结构**：

```json
{
  "tool_id": "mcp.huawei_mall.get_product_specs",
  "tool_name": "获取商品参数",
  "tool_type": "mcp",
  "source_type": "openapi",  // openapi / custom / system / third_party
  "description": "根据商品ID获取商品的详细参数规格信息",
  "version": "1.0.0",
  "category": "product",
  "tags": ["product", "specs", "query"],

  "mcp_config": {
    "server": "huawei_mall_mcp_server",
    "method": "tools/call",
    "tool_name": "get_product_specs"
  },

  "parameters": [
    {
      "name": "product_id",
      "type": "string",
      "required": true,
      "description": "商品唯一标识"
    },
    {
      "name": "fields",
      "type": "array",
      "required": false,
      "description": "需要返回的字段列表",
      "items": {
        "type": "string",
        "enum": ["screen", "camera", "battery", "processor"]
      }
    }
  ],

  "response_schema": {
    "type": "object",
    "properties": {
      "product_id": {"type": "string"},
      "specs": {"type": "object"}
    }
  },

  "examples": [
    {
      "request": {
        "product_id": "HUAWEI_Mate_X7_PRO",
        "fields": ["screen", "camera"]
      },
      "response": {
        "product_id": "HUAWEI_Mate_X7_PRO",
        "specs": {
          "screen": "6.7寸 OLED 屏幕",
          "camera": "5000万像素主摄"
        }
      }
    }
  ],

  "sla": {
    "avg_latency_ms": 200,
    "p95_latency_ms": 500,
    "availability": 0.999
  },

  "embeddings": [0.1, 0.2, ...]  // 用于语义检索
}
```

**存储方案**：
- 元数据存储：PostgreSQL
- 向量索引：Milvus/Faiss（用于语义检索）
- 缓存：Redis（热数据缓存）

#### 2.3.2 语义匹配与召回（REQ-TP-03-02）

**优先级**：P0（必须）

**功能描述**：
基于场景描述和槽位信息，召回最相关的MCP工具。

**需求细则**：

**召回策略**：

| 策略 | 权重 | 说明 |
|------|------|------|
| 语义匹配 | 0.5 | 基于Embedding计算场景与MCP工具描述的相似度 |
| 标签匹配 | 0.2 | 场景tags与工具tags的交集 |
| 分类匹配 | 0.1 | 场景category与工具category是否一致 |
| 历史成功率 | 0.1 | 该场景历史上使用该工具的成功率 |
| SLA评分 | 0.1 | 工具的延迟和可用性评分 |

**召回流程**：
```
输入：ScenarioContext
  ↓
生成场景描述（拼接scenario_name + description + slot_names）
  ↓
计算场景Embedding
  ↓
向量检索：召回Top-100候选MCP工具
  ↓
精排：
  - 语义匹配得分
  - 标签匹配得分
  - 历史成功率
  - SLA评分
  ↓
加权融合，选择Top-K（默认K=3）
  ↓
输出：候选MCP工具列表
```

**准确率要求**：Top-3召回准确率 ≥ 90%

#### 2.3.3 参数映射与校验（REQ-TP-03-03）

**优先级**：P0（必须）

**功能描述**：
将场景槽位映射到MCP工具参数，并校验参数完整性。

**需求细则**：

**映射规则**：

| 优先级 | 映射方式 | 说明 |
|--------|----------|------|
| 1 | 名称匹配 | 槽位名与参数名完全一致 |
| 2 | 类型匹配 | 槽位类型与参数类型一致 |
| 3 | 语义匹配 | 基于描述计算相似度 |
| 4 | 规则映射 | 预定义的映射规则 |

**参数转换**：
- 实体ID转换：entity_id → product_id
- 格式转换：日期、货币、单位等
- 默认值填充：可选参数使用默认值

**校验规则**：
1. 必填参数是否齐全
2. 参数类型是否正确
3. 参数值是否合法（范围、枚举等）
4. 参数组合是否合理（互斥、依赖）

**参数映射数据结构**：

```json
{
  "tool_id": "mcp.huawei_mall.get_product_specs",
  "param_bindings": [
    {
      "tool_param": "product_id",
      "slot_name": "product_model",
      "transform": "entity_to_product_id",
      "required": true,
      "value": "HUAWEI_Mate_X7_PRO"
    },
    {
      "tool_param": "fields",
      "slot_name": null,
      "default_value": ["screen", "camera", "battery"],
      "required": false
    }
  ],
  "validation_status": "passed"
}
```

#### 2.3.4 任务拆分与组合（REQ-TP-03-04）

**优先级**：P0（必须）

**功能描述**：
将场景拆分为多个任务，每个任务对应一个MCP工具调用，并生成备选方案。

**需求细则**：

**任务拆分策略**：
1. **单一工具完成**：场景功能简单，一个MCP工具即可完成
2. **多工具组合**：场景复杂，需要多个MCP工具协同完成
3. **依赖任务**：任务B依赖任务A的输出

**示例：多场景多任务拆分**

```
用户输入："我想了解华为 X7 的参数和价格，看看有什么优惠，还有哪里有货"

任务规划结果：

公共任务：
Task 0: 获取商品基本信息
  - Tool: mcp.huawei_mall.get_product_basic_info
  - 输入: product_model="华为 X7"
  - 输出: product_id, product_name, brand, category

场景1（product_spec_query）：
Task 1: 获取商品详细参数
  - Tool: mcp.huawei_mall.get_product_specs
  - 输入: product_id (来自Task 0)
  - 输出: specs (screen, camera, battery, processor, etc.)
  - 备选: mcp.third_party.product_details

场景2（phone_price_comparison）：
Task 2: 获取京东价格
  - Tool: mcp.jd.get_product_price
  - 输入: product_id (来自Task 0)
  - 输出: jd_price, jd_url
Task 3: 获取天猫价格
  - Tool: mcp.tmall.get_product_price
  - 输入: product_id (来自Task 0)
  - 输出: tmall_price, tmall_url
Task 4: 获取拼多多价格
  - Tool: mcp.pdd.get_product_price
  - 输入: product_id (来自Task 0)
  - 输出: pdd_price, pdd_url
Task 5: 价格对比分析
  - Tool: mcp.price_analyzer.compare
  - 输入: prices (来自Task 2/3/4)
  - 输出: lowest_price, best_platform, price_comparison

场景3（promotion_query）：
Task 6: 获取促销活动
  - Tool: mcp.huawei_mall.get_promotions
  - 输入: product_id (来自Task 0)
  - 输出: promotions (discount, coupon, gift, etc.)
  - 备选: mcp.promotion_service.query

场景4（stock_query）：
Task 7: 查询库存
  - Tool: mcp.huawei_mall.get_stock
  - 输入: product_id (来自Task 0), platform
  - 输出: stock_info (availability, quantity, etc.)
  - 备选: mcp.inventory_service.check
```

**备选方案配置**：
- 每个任务可配置1-2个备选MCP工具
- 主工具失败时自动切换到备选工具
- 所有备选都失败时，根据任务重要性决定是否跳过

---

### 2.4 单点规划 - A2A Agent召回（REQ-TP-04）

**说明**：Agent使用A2A（Agent-to-Agent）协议进行通信和协作，本模块负责选择合适的Agent来处理复杂场景。

#### 2.4.1 A2A Agent能力注册（REQ-TP-04-01）

**优先级**：P1（重要）

**功能描述**：
管理A2A Agent注册中心，维护Agent能力元数据。

**需求细则**：

**A2A Agent Metadata 数据结构**：

```json
{
  "agent_id": "a2a.customer_service_agent",
  "agent_name": "客服Agent",
  "agent_type": "conversational",
  "protocol": "a2a",
  "description": "处理客户咨询、投诉、售后等服务",
  "version": "2.0.0",
  "category": "customer_service",
  "tags": ["customer", "service", "qa"],

  "capabilities": [
    "product_consultation",
    "complaint_handling",
    "after_sales_service",
    "intent_clarification"
  ],

  "a2a_config": {
    "endpoint": "http://customer-service-agent.internal:8080/a2a",
    "protocol_version": "1.0",
    "auth_type": "jwt",
    "supported_operations": ["invoke", "query_status", "cancel"]
  },

  "input_schema": {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "用户咨询内容"},
      "context": {
        "type": "object",
        "description": "上下文信息",
        "properties": {
          "user_id": {"type": "string"},
          "session_id": {"type": "string"},
          "history": {"type": "array"}
        }
      }
    }
  },

  "output_schema": {
    "type": "object",
    "properties": {
      "response": {"type": "string", "description": "Agent响应"},
      "confidence": {"type": "number", "description": "置信度"},
      "actions": {"type": "array", "description": "建议的后续动作"}
    }
  },

  "execution_config": {
    "timeout_ms": 10000,
    "max_retries": 1,
    "async": true
  },

  "sla": {
    "avg_latency_ms": 2000,
    "p95_latency_ms": 5000,
    "availability": 0.99
  },

  "embeddings": [0.1, 0.2, ...]  // 用于语义检索
}
```

#### 2.4.2 A2A Agent选择策略（REQ-TP-04-02）

**优先级**：P1（重要）

**功能描述**：
基于场景需求，选择合适的A2A Agent。

**需求细则**：

**选择策略**：
1. **能力匹配**：场景需要的能力与A2A Agent提供的能力匹配
2. **专业度匹配**：Agent是否擅长该领域
3. **负载均衡**：优先选择负载较低的Agent
4. **历史表现**：Agent在该场景的历史成功率
5. **协议兼容性**：确保A2A协议版本兼容

**召回流程**：
```
输入：ScenarioContext
  ↓
识别场景类型和需要的能力
  ↓
从Agent注册中心查询支持该能力的Agent
  ↓
能力匹配 + 专业度评分
  ↓
负载检查：排除高负载Agent
  ↓
历史表现：加权历史成功率
  ↓
选择Top-1 Agent
  ↓
输出：目标Agent及配置
```

#### 2.4.3 A2A Agent协作模式（REQ-TP-04-03）

**优先级**：P2（可选）

**功能描述**：
支持多个A2A Agent的协作，通过A2A协议完成复杂任务。

**需求细则**：

**协作模式**：

| 模式 | 说明 | 示例 |
|------|------|------|
| 串行模式 | Agent A完成后，Agent B继续 | 订单处理 → 支付Agent → 物流Agent |
| 并行模式 | 多个Agent同时工作 | 多渠道客服Agent并行处理 |
| 协商模式 | Agent间通过协商达成一致 | 多个推荐Agent投票决定推荐结果 |

#### 2.4.4 A2A Agent调用配置（REQ-TP-04-04）

**优先级**：P1（重要）

**功能描述**：
配置A2A Agent调用的参数和策略。

**需求细则**：
1. 输入参数映射
2. 超时配置
3. 重试策略
4. 异步调用配置
5. 回调机制

---

### 2.5 知识检索集成（REQ-TP-05）

#### 2.5.1 调用知识检索服务（REQ-TP-05-01）

**优先级**：P1（重要）

**功能描述**：
调用独立的知识检索服务，获取相关知识增强规划。

**需求细则**：

**调用时机**：
1. 场景需要背景知识时（如商品推荐）
2. API召回结果不理想时（需要知识辅助）
3. 用户画像不完整时（需要补充信息）

**知识检索服务接口**：
- 接口：`POST /api/v1/knowledge/search`
- 功能：多路召回、统一排序、语义化检索

**请求参数**：

```json
{
  "query": "华为 X7 手机参数",
  "query_type": "semantic",
  "filters": {
    "category": ["product", "specs"],
    "source": ["knowledge_base", "user_manual"]
  },
  "top_k": 5,
  "rerank": true
}
```

**响应参数**：

```json
{
  "request_id": "kr_20260113_001",
  "results": [
    {
      "doc_id": "doc_001",
      "content": "华为 Mate X7 Pro 配备 6.7 寸 OLED 屏幕...",
      "score": 0.92,
      "source": "product_knowledge_base",
      "metadata": {
        "product_id": "HUAWEI_Mate_X7_PRO",
        "category": "specs"
      }
    }
  ],
  "latency_ms": 120
}
```

#### 2.5.2 多路召回结果融合（REQ-TP-05-02）

**优先级**：P1（重要）

**功能描述**：
融合知识检索服务返回的多路召回结果。

**需求细则**：
1. 支持多个召回策略：向量检索、关键词检索、图谱检索
2. 统一排序：基于相关性、新鲜度、可信度等维度
3. 去重：相同或高度相似的结果去重

**融合策略**：
- 加权融合：不同召回路径的权重
- 归一化：统一不同召回路径的分数尺度
- 重排序：基于场景特征重新排序

#### 2.5.3 知识注入策略（REQ-TP-05-03）

**优先级**：P1（重要）

**功能描述**：
将检索到的知识注入到执行计划中。

**需求细则**：

**注入方式**：
1. **参数增强**：将知识作为额外参数传递给API/工具/Agent
2. **上下文增强**：将知识添加到LLM的上下文中
3. **决策增强**：将知识用于优化规划决策

**示例**：
```
场景：商品推荐
检索知识：用户历史购买记录、用户偏好标签、热门商品
注入方式：作为额外参数传递给推荐API
API调用：recommend(user_id=X, context={history: [...], preferences: [...], hot_products: [...]})
```

---

### 2.6 执行计划生成（REQ-TP-06）

#### 2.6.1 任务序列构建（REQ-TP-06-01）

**优先级**：P0（必须）

**功能描述**：
基于全局规划和单点规划结果，构建完整的任务序列。

**需求细则**：

**任务序列生成流程**：
```
输入：场景列表、召回结果、依赖关系
  ↓
按照场景排序遍历每个场景
  ↓
为每个场景生成任务：
  - task_type: api_call / tool_call / agent_call
  - target: API/工具/Agent的调用目标
  - input_params: 输入参数
  - param_binding: 参数绑定关系
  - dependencies: 依赖的其他任务
  - execution_config: 执行配置
  ↓
组装任务序列
  ↓
输出：ExecutionPlan
```

**Task 数据结构**（详见[4.1 数据模型](#41-核心数据模型索引)）

#### 2.6.2 参数绑定与传递（REQ-TP-06-02）

**优先级**：P0（必须）

**功能描述**：
定义任务间的参数传递关系。

**需求细则**：

**参数来源**：

| 来源类型 | 说明 | 示例 |
|----------|------|------|
| scenario_slot | 来自场景槽位 | product_model从槽位获取 |
| task_output | 来自其他任务输出 | task_001的output.product_id |
| user_profile | 来自用户画像 | user.preferences.platforms |
| context | 来自会话上下文 | context.last_product_id |
| default_value | 使用默认值 | fields=["screen", "camera"] |

**参数传递示例**：

```json
{
  "task_id": "task_002",
  "scenario_id": "phone_price_comparison",
  "input_params": {
    "product_id": null,  // 需要绑定
    "platforms": null    // 需要绑定
  },
  "param_binding": {
    "product_id": {
      "source": "task_output",
      "task_id": "task_001",
      "output_field": "product_id",
      "required": true
    },
    "platforms": {
      "source": "user_profile",
      "field": "preferences.default_platforms",
      "default_value": ["JD", "TMALL"],
      "required": false
    }
  }
}
```

#### 2.6.3 依赖关系定义（REQ-TP-06-03）

**优先级**：P0（必须）

**功能描述**：
定义任务间的依赖关系，确保执行顺序正确。

**需求细则**：

**依赖类型**：
- **强依赖**：任务B必须等任务A完成后才能执行
- **弱依赖**：任务B优先等任务A完成，但A失败时B仍可执行
- **可选依赖**：任务B可以使用任务A的输出，但不强制

**依赖定义示例**：

```json
{
  "task_id": "task_002",
  "dependencies": [
    {
      "task_id": "task_001",
      "dependency_type": "strong",
      "wait_for_completion": true,
      "failure_handling": "skip_task"  // skip_task / use_default / continue
    }
  ]
}
```

#### 2.6.4 异常处理配置（REQ-TP-06-04）

**优先级**：P0（必须）

**功能描述**：
为每个任务配置异常处理策略。

**需求细则**：

**执行配置**：

```json
{
  "execution_config": {
    "timeout_ms": 3000,
    "retry_policy": {
      "max_attempts": 2,
      "backoff_strategy": "exponential",  // fixed / exponential / linear
      "backoff_base_ms": 100,
      "retry_on": ["timeout", "5xx_error", "network_error"]
    },
    "fallback_strategy": {
      "enabled": true,
      "fallback_task_id": "task_001_fallback",
      "fallback_on": ["all_retries_failed", "api_unavailable"]
    },
    "error_handling": {
      "on_failure": "continue",  // continue / skip_scenario / stop_all
      "collect_error_details": true
    }
  }
}
```

**字段说明**：

| 字段 | 说明 |
|------|------|
| timeout_ms | 任务超时时间（毫秒） |
| max_attempts | 最大重试次数 |
| backoff_strategy | 重试退避策略：固定间隔/指数退避/线性增长 |
| retry_on | 触发重试的错误类型 |
| fallback_task_id | 降级任务ID |
| on_failure | 失败后的处理：继续/跳过场景/停止所有 |

---

### 2.7 动态调整机制（REQ-TP-07）

#### 2.7.1 调整触发条件（REQ-TP-07-01）

**优先级**：P1（重要）

**功能描述**：
定义触发计划调整的条件。

**需求细则**：

**触发条件**：

| 条件类型 | 说明 | 示例 |
|----------|------|------|
| 任务失败 | 任务执行失败且无降级方案 | API调用失败，无备选API |
| 任务超时 | 任务执行超时 | API响应超过3秒 |
| 返回异常 | 任务返回非预期结果 | API返回空数据或错误格式 |
| 发现新信息 | 执行中发现需要补充的信息 | 商品查询发现需要先验证库存 |
| 用户干预 | 用户主动修改请求 | 用户补充或修正槽位 |

**监听机制**：
1. 任务执行模块实时上报任务状态
2. 规划模块订阅任务状态变化
3. 触发条件满足时，启动调整流程

#### 2.7.2 调整策略（REQ-TP-07-02）

**优先级**：P1（重要）

**功能描述**：
根据触发条件，选择合适的调整策略。

**需求细则**：

**调整策略**：

| 策略 | 适用场景 | 说明 |
|------|----------|------|
| 重试当前任务 | 临时性失败 | 增加重试次数或延长超时 |
| 切换备选方案 | 主方案失败 | 使用备选API/工具/Agent |
| 补充前置任务 | 缺少依赖 | 在当前任务前插入新任务 |
| 跳过当前任务 | 非关键任务失败 | 标记为失败，继续后续任务 |
| 调整参数 | 参数问题 | 修改任务输入参数 |
| 终止场景 | 关键任务失败 | 终止当前场景，继续其他场景 |
| 终止所有 | 严重错误 | 终止整个执行计划 |

**调整流程**：
```
接收任务状态变化事件
  ↓
分析失败原因
  ↓
查找可用的调整策略
  ↓
选择最优调整策略
  ↓
生成调整计划（新任务或修改现有任务）
  ↓
更新ExecutionPlan
  ↓
通知任务执行模块
```

#### 2.7.3 计划版本管理（REQ-TP-07-03）

**优先级**：P1（重要）

**功能描述**：
维护执行计划的多个版本，记录调整历史。

**需求细则**：

**版本管理**：
1. 初始版本：v1，初始规划生成的计划
2. 调整版本：v2, v3, ...，每次调整生成新版本
3. 版本记录：记录每个版本的变更内容、原因、时间
4. 版本限制：最多保留10个版本

**版本数据结构**：

```json
{
  "plan_id": "plan_20260113_001",
  "version": 2,
  "previous_version": 1,
  "adjustment_history": [
    {
      "version": 2,
      "timestamp": "2026-01-13T10:31:00Z",
      "trigger": "task_failed",
      "trigger_details": {
        "task_id": "task_001",
        "error": "API调用超时"
      },
      "adjustment": "switch_to_fallback",
      "changes": [
        {
          "type": "task_updated",
          "task_id": "task_001",
          "field": "target.api_id",
          "old_value": "huawei_mall_api.product.get_specs",
          "new_value": "huawei_mall_api.product.get_info"
        }
      ]
    }
  ]
}
```

#### 2.7.4 回滚机制（REQ-TP-07-04）

**优先级**：P2（可选）

**功能描述**：
支持计划回滚到之前的版本。

**需求细则**：
1. **不支持执行回滚**：已执行的任务不可撤销
2. **支持计划回滚**：可以恢复到之前的计划版本
3. **使用场景**：调整后的计划仍然失败，需要尝试其他调整策略

---

### 2.8 降级与容错（REQ-TP-08）

#### 2.8.1 MCP工具不可用时的降级策略（REQ-TP-08-01）

**优先级**：P0（必须）

**功能描述**：
当MCP工具不可用时，自动降级到备选方案。

**需求细则**：

**降级层次**：

| 层次 | 降级方案 | 说明 |
|------|----------|------|
| Level 1 | 备选MCP工具 | 切换到功能相似的其他MCP工具 |
| Level 2 | A2A Agent调用 | 使用A2A Agent处理 |
| Level 3 | 缓存数据 | 使用历史缓存数据 |
| Level 4 | 跳过任务 | 标记失败，继续后续任务 |

**降级决策**：
1. 检查备选MCP工具是否可用
2. 检查是否有能力相近的A2A Agent
3. 检查是否有可用的缓存数据
4. 评估任务重要性，决定是否跳过

#### 2.8.2 A2A Agent调用失败的容错机制（REQ-TP-08-02）

**优先级**：P1（重要）

**功能描述**：
处理A2A Agent调用失败的情况。

**需求细则**：

**容错策略**：
1. **重试**：短暂失败时重试
2. **切换Agent**：当前Agent失败，切换到备选Agent
3. **降级为MCP工具**：Agent不可用，降级为MCP工具调用
4. **跳过任务**：非关键任务失败时跳过

**失败分类**：
- **临时性失败**：网络抖动、Agent重启 → 重试
- **永久性失败**：Agent下线、协议不兼容 → 切换备选或降级
- **参数错误**：参数不合法 → 调整参数或跳过

#### 2.8.3 部分任务失败的处理（REQ-TP-08-03）

**优先级**：P0（必须）

**功能描述**：
当多任务场景中部分任务失败时的处理策略。

**需求细则**：

**处理策略**：

| 任务类型 | 失败后处理 | 说明 |
|----------|------------|------|
| 关键任务 | 终止场景 | 该场景后续任务不再执行 |
| 重要任务 | 尝试降级 | 尝试备选方案，失败则终止场景 |
| 可选任务 | 继续执行 | 标记失败，继续后续任务 |

**配置示例**：

```json
{
  "task_id": "task_001",
  "priority": 10,
  "optional": false,  // false表示关键任务
  "execution_config": {
    "error_handling": {
      "on_failure": "stop_scenario"  // 失败时终止场景
    }
  }
}
```

#### 2.8.4 超时和重试策略（REQ-TP-08-04）

**优先级**：P0（必须）

**功能描述**：
定义任务超时和重试的详细策略。

**需求细则**：

**超时配置**：

| 任务类型 | 超时时间 | 说明 |
|----------|----------|------|
| MCP工具调用 | 3000ms | 大部分MCP工具在3秒内响应 |
| A2A Agent调用 | 10000ms | Agent处理复杂，需要更长时间 |
| 知识检索 | 2000ms | 检索应该快速响应 |

**重试策略**：

```json
{
  "retry_policy": {
    "max_attempts": 2,
    "backoff_strategy": "exponential",
    "backoff_base_ms": 100,
    "backoff_multiplier": 2,
    "max_backoff_ms": 5000,
    "retry_on": [
      "timeout",
      "network_error",
      "5xx_error",
      "rate_limit_error"
    ],
    "no_retry_on": [
      "4xx_error",
      "auth_error",
      "validation_error"
    ]
  }
}
```

**重试间隔计算**：
- 固定间隔：每次重试间隔固定时间
- 线性增长：每次重试间隔线性增长（100ms, 200ms, 300ms）
- 指数退避：每次重试间隔指数增长（100ms, 200ms, 400ms, 800ms）

---

## 3. 非功能需求

### 3.1 性能要求（NFR-TP-01）

| 指标 | 目标值 | 测量方法 |
|------|--------|----------|
| P95延迟（单场景） | < 200ms | 监控系统统计 |
| P95延迟（多场景） | < 500ms | 监控系统统计 |
| P99延迟（单场景） | < 500ms | 监控系统统计 |
| P99延迟（多场景） | < 1000ms | 监控系统统计 |
| 平均延迟 | < 150ms | 监控系统统计 |
| 吞吐量 | > 500 QPS | 压测环境验证 |
| API召回耗时 | < 100ms | 代码埋点 |
| 知识检索耗时 | < 200ms | 代码埋点 |

### 3.2 准确率要求（NFR-TP-02）

| 指标 | 目标值 | 测量方法 |
|------|--------|----------|
| MCP工具召回Top-1准确率 | ≥ 80% | 人工标注测试集 |
| MCP工具召回Top-3准确率 | ≥ 90% | 人工标注测试集 |
| A2A Agent选择准确率 | ≥ 90% | 人工标注测试集 |
| 参数映射准确率 | ≥ 95% | 人工标注测试集 |
| 依赖识别准确率 | ≥ 92% | 人工标注测试集 |

### 3.3 可用性要求（NFR-TP-03）

| 指标 | 目标值 |
|------|--------|
| 系统可用性 | ≥ 99.9% |
| MCP工具召回降级可用性 | ≥ 95%（降级到规则匹配） |
| 计划生成成功率 | ≥ 98% |
| 降级策略触发率 | < 10% |

### 3.4 可扩展性要求（NFR-TP-04）

1. 支持水平扩展，无状态设计
2. 支持MCP工具/A2A Agent动态注册
3. 支持召回策略动态配置
4. 支持降级策略动态调整
5. 预留多模态输入接口

### 3.5 安全性要求（NFR-TP-05）

1. MCP工具调用需鉴权和加密
2. 敏感参数需脱敏处理（日志中）
3. MCP工具调用需权限校验
4. A2A Agent调用需安全认证（JWT）
5. 支持数据加密传输（HTTPS）

### 3.6 可观测性要求（NFR-TP-06）

1. 所有关键环节需埋点监控
2. 支持链路追踪（Trace ID）
3. 支持日志分级（DEBUG/INFO/WARN/ERROR）
4. 支持实时告警（延迟、错误率、召回准确率）
5. 提供监控大盘（Grafana）

---

## 4. 数据模型

### 4.1 核心数据模型索引

| 数据模型 | 用途 | 定义位置 |
|----------|------|----------|
| **ExecutionPlan（执行计划）** | 完整的执行计划协议 | 本节4.1.1 |
| **Task（任务定义）** | 单个任务的详细定义 | 本节4.1.2 |
| **MCP Tool Metadata（MCP工具元数据）** | MCP工具注册信息 | 本节4.1.3 |
| **A2A Agent Metadata（A2A Agent元数据）** | Agent注册信息 | 本节4.1.4 |
| **PlanningContext（规划上下文）** | 规划所需的上下文信息 | [2.1.2](#212-上下文装载req-tp-01-02) |

#### 4.1.1 ExecutionPlan（执行计划）

```json
{
  "plan_id": "plan_20260113_001",
  "request_id": "req_20260109_1234567890",
  "session_id": "sess_001",
  "user_id": "user_12345",
  "version": 1,
  "status": "ready",
  "created_at": "2026-01-13T10:30:00Z",
  "updated_at": "2026-01-13T10:30:00Z",

  "tasks": [
    {
      "task_id": "task_001",
      "sequence": 1,
      "task_type": "api_call",
      "scenario_id": "product_spec_query",
      "scenario_name": "商品参数查询",

      "target": {
        "type": "api",
        "api_id": "huawei_mall_api.product.get_specs",
        "api_name": "获取商品参数",
        "endpoint": "https://api.huawei-mall.com/v1/product/specs",
        "method": "GET"
      },

      "input_params": {
        "product_id": "HUAWEI_Mate_X7_PRO",
        "fields": ["screen", "camera", "battery"]
      },

      "param_binding": {
        "product_id": {
          "source": "scenario_slot",
          "slot_name": "product_model",
          "transform": "entity_to_product_id"
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "product_id": "string",
          "specs": "object"
        }
      },

      "dependencies": [],

      "execution_config": {
        "timeout_ms": 3000,
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": true,
          "fallback_task_id": "task_001_fallback"
        }
      },

      "priority": 10,
      "optional": false
    }
  ],

  "global_config": {
    "execution_mode": "sequential",
    "timeout_ms": 30000,
    "stop_on_first_error": false
  },

  "adjustment_history": [],

  "metadata": {
    "planning_latency_ms": 150,
    "api_recall_count": 3,
    "tool_recall_count": 1,
    "agent_recall_count": 0,
    "knowledge_query_count": 2
  }
}
```

**字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| plan_id | string | 执行计划唯一标识 |
| request_id | string | 请求ID（来自感知输入） |
| session_id | string | 会话ID |
| user_id | string | 用户ID |
| version | integer | 计划版本号 |
| status | enum | 计划状态：ready / executing / adjusting / completed / failed |
| tasks | array | 任务序列 |
| global_config | object | 全局执行配置 |
| adjustment_history | array | 调整历史记录 |
| metadata | object | 规划元数据 |

#### 4.1.2 Task（任务定义）

```json
{
  "task_id": "task_001",
  "sequence": 1,
  "task_type": "api_call",
  "scenario_id": "product_spec_query",
  "scenario_name": "商品参数查询",

  "target": {
    "type": "api",
    "api_id": "huawei_mall_api.product.get_specs",
    "api_name": "获取商品参数",
    "endpoint": "https://api.huawei-mall.com/v1/product/specs",
    "method": "GET"
  },

  "input_params": {
    "product_id": "HUAWEI_Mate_X7_PRO",
    "fields": ["screen", "camera", "battery"]
  },

  "param_binding": {
    "product_id": {
      "source": "scenario_slot",
      "slot_name": "product_model",
      "transform": "entity_to_product_id"
    }
  },

  "expected_output": {
    "type": "json",
    "schema": {
      "product_id": "string",
      "specs": "object"
    }
  },

  "dependencies": [
    {
      "task_id": "task_000",
      "dependency_type": "strong",
      "wait_for_completion": true,
      "failure_handling": "skip_task"
    }
  ],

  "execution_config": {
    "timeout_ms": 3000,
    "retry_policy": {...},
    "fallback_strategy": {...},
    "error_handling": {...}
  },

  "priority": 10,
  "optional": false
}
```

**字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| task_id | string | 任务唯一标识 |
| sequence | integer | 任务序号 |
| task_type | enum | 任务类型：api_call / tool_call / agent_call / knowledge_query |
| scenario_id | string | 所属场景ID |
| target | object | 调用目标（API/工具/Agent） |
| input_params | object | 输入参数 |
| param_binding | object | 参数绑定关系 |
| expected_output | object | 期望输出 |
| dependencies | array | 依赖的其他任务 |
| execution_config | object | 执行配置 |
| priority | integer | 优先级（1-10） |
| optional | boolean | 是否可选 |

#### 4.1.3 API Metadata（API元数据）

```json
{
  "api_id": "huawei_mall_api.product.get_specs",
  "api_name": "获取商品参数",
  "description": "根据商品ID获取商品的详细参数",
  "endpoint": "https://api.huawei-mall.com/v1/product/specs",
  "method": "GET",
  "version": "1.0.0",
  "category": "product",
  "tags": ["product", "specs", "query"],

  "parameters": [
    {
      "name": "product_id",
      "type": "string",
      "required": true,
      "description": "商品唯一标识"
    },
    {
      "name": "fields",
      "type": "array",
      "required": false,
      "description": "需要返回的字段列表"
    }
  ],

  "response_schema": {
    "type": "object",
    "properties": {
      "product_id": {"type": "string"},
      "specs": {"type": "object"}
    }
  },

  "examples": [
    {
      "request": {
        "product_id": "HUAWEI_Mate_X7_PRO",
        "fields": ["screen", "camera"]
      },
      "response": {
        "product_id": "HUAWEI_Mate_X7_PRO",
        "specs": {
          "screen": "6.7寸 OLED",
          "camera": "5000万像素"
        }
      }
    }
  ],

  "sla": {
    "avg_latency_ms": 200,
    "p95_latency_ms": 500,
    "availability": 0.999
  },

  "embeddings": [0.1, 0.2, ...]  // 用于语义检索
}
```

#### 4.1.4 A2A Agent Metadata（A2A Agent元数据）

详见 [2.4.1 A2A Agent能力注册](#241-a2a-agent能力注册req-tp-04-01)

**说明**：
- MCP Tool Metadata详见 [2.3.1 MCP工具元数据管理](#231-mcp工具元数据管理req-tp-03-01)
- A2A Agent Metadata详见 [2.4.1 A2A Agent能力注册](#241-a2a-agent能力注册req-tp-04-01)
- 完整的ExecutionPlan示例详见 `requirements/02_execution_plan_example.md`

### 4.2 数据关系说明

```
┌─────────────────────────────────────────────────────────┐
│              感知输入模块输出                            │
│         (PerceptionResponse)                            │
└─────────────────────────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────┐
        │      任务规划模块                    │
        │  ┌──────────────┐  ┌──────────────┐ │
        │  │ 全局规划     │  │ 单点规划     │ │
        │  │ 场景编排     │  │ MCP工具/     │ │
        │  │ 依赖分析     │  │ A2A Agent    │ │
        │  │              │  │ 召回         │ │
        │  └──────────────┘  └──────────────┘ │
        └──────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────┐
        │      执行计划生成                    │
        │  ExecutionPlan                       │
        │    ├─ Task 0 (公共任务)             │
        │    ├─ Task 1 (MCP Tool Call)         │
        │    ├─ Task 2-5 (MCP Tool Call)       │
        │    └─ Task 6-7 (MCP Tool Call)       │
        └──────────────────────────────────────┘
                           │
                           ▼
        ┌──────────────────────────────────────┐
        │      任务执行模块                    │
        └──────────────────────────────────────┘
```

### 4.3 数据存储说明

| 数据模型 | 存储介质 | 生命周期 | 访问模式 |
|----------|----------|----------|----------|
| ExecutionPlan | Redis | 请求级（1小时TTL） | 读写频繁 |
| MCP Tool Metadata | PostgreSQL + Milvus | 永久存储 | 读多写少 |
| A2A Agent Metadata | PostgreSQL + Milvus | 永久存储 | 读多写少 |
| PlanningContext | 临时（内存） | 请求级 | 一次性 |

### 4.4 数据一致性保障

1. **ExecutionPlan更新**：
   - 动态调整时生成新版本
   - 使用版本号管理变更
   - 调整历史记录到adjustment_history

2. **元数据更新**：
   - MCP工具/A2A Agent注册时更新元数据
   - 更新后重建向量索引
   - 使用乐观锁避免并发冲突

3. **召回结果缓存**：
   - 相同场景的召回结果缓存（会话级）
   - 元数据更新后失效缓存
   - 缓存有效期：30分钟

---

## 5. 接口定义

### 5.1 输入接口

#### 5.1.1 任务规划API

**接口路径**：`POST /api/v1/planning/create`

**请求参数**：

```json
{
  "request_id": "req_20260109_1234567890",
  "session_id": "sess_001",
  "user_id": "user_12345",
  "perception_output": {
    "status": "READY",
    "execution_plan": [
      {
        "sequence": 1,
        "scenario_id": "product_spec_query",
        "scenario_name": "商品参数查询",
        "slots": {
          "product_model": "HUAWEI_Mate_X7_PRO"
        },
        "slot_sources": {...}
      }
    ],
    "context_snapshot": {
      "blackboard": {...}
    }
  }
}
```

**响应参数**：

```json
{
  "request_id": "req_20260109_1234567890",
  "plan_id": "plan_20260113_001",
  "session_id": "sess_001",
  "user_id": "user_12345",
  "timestamp": "2026-01-13T10:30:00Z",

  "status": "ready",

  "execution_plan": {
    "plan_id": "plan_20260113_001",
    "version": 1,
    "tasks": [...],
    "global_config": {...}
  },

  "trace": {
    "planning_latency_ms": 150,
    "stages": [
      {"stage": "input_validation", "duration_ms": 5},
      {"stage": "global_planning", "duration_ms": 30},
      {"stage": "api_recall", "duration_ms": 80},
      {"stage": "plan_generation", "duration_ms": 35}
    ]
  },

  "errors": [],
  "warnings": []
}
```

**状态码说明**：

| 状态 | 说明 |
|------|------|
| ready | 计划已生成，可执行 |
| failed | 规划失败 |

### 5.2 输出接口

任务规划模块的输出即为上述响应参数中的execution_plan，将传递给任务执行模块。

### 5.3 外部依赖接口

#### 5.3.1 知识检索服务API

```
POST /api/v1/knowledge/search
```

详见 [2.5.1 调用知识检索服务](#251-调用知识检索服务req-tp-05-01)

#### 5.3.2 MCP工具注册中心API

```
GET /api/v1/registry/mcp_tool/search?query={query}&category={category}&source_type={type}&top_k={k}
POST /api/v1/registry/mcp_tool/register
PUT /api/v1/registry/mcp_tool/{tool_id}
DELETE /api/v1/registry/mcp_tool/{tool_id}
GET /api/v1/registry/mcp_tool/{tool_id}
```

**说明**：
- source_type: openapi / custom / system / third_party
- 支持语义检索（基于embeddings）
- 支持标签和分类过滤

#### 5.3.3 A2A Agent注册中心API

```
GET /api/v1/registry/a2a_agent/search?query={query}&capability={capability}&top_k={k}
POST /api/v1/registry/a2a_agent/register
PUT /api/v1/registry/a2a_agent/{agent_id}
DELETE /api/v1/registry/a2a_agent/{agent_id}
GET /api/v1/registry/a2a_agent/{agent_id}
GET /api/v1/registry/a2a_agent/{agent_id}/health
```

**说明**：
- capability: 能力标签，支持多个
- 支持语义检索（基于embeddings）
- 支持健康检查接口

#### 5.3.4 会话存储API

基于 Redis 实现，使用标准 Redis 命令。

---

## 6. 异常处理

### 6.1 错误码规范

| 错误码 | 错误类型 | 错误信息 | 用户提示 | 处理建议 |
|--------|----------|----------|----------|----------|
| 4001 | INVALID_INPUT_STATUS | 输入状态无效 | 系统内部错误，请重试 | 检查感知输入模块输出 |
| 4002 | EMPTY_EXECUTION_PLAN | 执行计划为空 | 未识别到有效场景 | 检查感知输入模块输出 |
| 4003 | MISSING_REQUIRED_SLOT | 缺少必填槽位 | 请补充必要信息 | 返回感知输入模块澄清 |
| 4004 | INVALID_SLOT_TYPE | 槽位类型不匹配 | 参数类型错误 | 检查槽位定义 |
| 4005 | INVALID_SESSION | 会话无效或已过期 | 会话已过期，请重新开始 | 创建新会话 |
| 4101 | CIRCULAR_DEPENDENCY | 检测到循环依赖 | 场景依赖关系异常 | 调整场景顺序 |
| 4201 | MCP_TOOL_RECALL_FAILED | MCP工具召回失败 | 暂无可用的服务 | 降级到规则匹配 |
| 4202 | NO_MCP_TOOL_MATCHED | 未找到匹配的MCP工具 | 该功能暂不支持 | 返回不支持提示 |
| 4203 | PARAM_MAPPING_FAILED | 参数映射失败 | 参数无法匹配 | 检查槽位定义 |
| 4301 | A2A_AGENT_RECALL_FAILED | A2A Agent召回失败 | Agent服务异常 | 降级或跳过 |
| 4401 | KNOWLEDGE_SEARCH_FAILED | 知识检索失败 | - | 跳过知识增强 |
| 5001 | PLANNING_TIMEOUT | 规划超时 | 系统繁忙，请稍后重试 | 记录日志，返回错误 |
| 5002 | INTERNAL_ERROR | 内部错误 | 系统内部错误 | 记录日志，返回错误 |

### 6.2 异常处理流程

```
异常发生
  ↓
识别异常类型
  ↓
├─ 输入异常（40xx） → 返回错误，提示用户或返回感知输入
├─ 召回异常（42xx-45xx） → 尝试降级或跳过
└─ 系统异常（50xx） → 记录日志，返回错误
  ↓
记录异常日志
  ↓
触发告警（如需）
  ↓
返回错误响应
```

---

## 7. 测试要点

### 7.1 功能测试

#### 7.1.1 正常场景

| 用例ID | 测试场景 | 输入 | 预期输出 |
|--------|----------|------|----------|
| TC-001 | 单场景规划 | 感知输入包含1个场景 | 生成1个任务的执行计划 |
| TC-002 | 多场景规划 | 感知输入包含2个场景 | 生成2个任务的执行计划，按序排列 |
| TC-003 | 依赖识别 | 场景2依赖场景1的输出 | 正确识别依赖，场景1优先执行 |
| TC-004 | API召回 | 场景需要API调用 | 召回Top-3 API，参数映射正确 |
| TC-005 | 工具召回 | 场景需要工具调用 | 召回合适的工具，配置正确 |
| TC-006 | 知识增强 | 场景需要知识检索 | 成功调用知识检索服务，结果注入 |

#### 7.1.2 异常场景

| 用例ID | 测试场景 | 输入 | 预期输出 |
|--------|----------|------|----------|
| TC-101 | 输入状态错误 | status=NEED_CLARIFICATION | 返回4001错误 |
| TC-102 | 空执行计划 | execution_plan=[] | 返回4002错误 |
| TC-103 | 循环依赖 | 场景A依赖B，B依赖A | 返回4101错误 |
| TC-104 | API召回失败 | API注册中心不可用 | 降级到规则匹配或返回错误 |
| TC-105 | 参数映射失败 | 槽位无法映射到API参数 | 返回4203错误或使用默认值 |

#### 7.1.3 边界场景

| 用例ID | 测试场景 | 输入 | 预期输出 |
|--------|----------|------|----------|
| TC-201 | 大量场景 | 10个场景 | 正常生成10个任务，延迟<1秒 |
| TC-202 | 复杂依赖 | 5个场景，交织依赖 | 正确拓扑排序 |
| TC-203 | 所有API不可用 | API注册中心返回空 | 降级或返回不支持 |
| TC-204 | 超时场景 | 规划耗时>2秒 | 返回5001超时错误 |

### 7.2 性能测试

| 测试项 | 并发量 | 预期结果 |
|--------|--------|----------|
| 压力测试 | 500 QPS | P95 < 500ms |
| 负载测试 | 持续300 QPS，1小时 | 无内存泄漏，性能稳定 |
| 峰值测试 | 瞬时1000 QPS | 系统不崩溃，限流生效 |
| API召回性能 | 100 QPS | P95 < 100ms |
| 工具召回性能 | 100 QPS | P95 < 150ms |

### 7.3 准确率测试

| 测试项 | 测试集规模 | 预期准确率 |
|--------|-----------|-----------| | API召回Top-1 | 1000条 | ≥ 80% |
| API召回Top-3 | 1000条 | ≥ 90% |
| 工具召回Top-3 | 500条 | ≥ 85% |
| Agent选择 | 300条 | ≥ 90% |
| 参数映射 | 1000条 | ≥ 95% |
| 依赖识别 | 500条 | ≥ 92% |

### 7.4 容错测试

| 测试项 | 模拟场景 | 预期结果 |
|--------|----------|----------|
| API注册中心故障 | Mock返回500 | 降级到规则匹配 |
| 知识检索超时 | Mock延迟5秒 | 跳过知识增强，继续规划 |
| 部分API不可用 | 主API不可用 | 切换到备选API |
| Redis故障 | 关闭Redis | 使用临时内存存储 |

---

## 8. 验收标准

### 8.1 功能验收

- [ ] 所有P0功能需求已实现
- [ ] 所有P1功能需求已实现（或明确延期）
- [ ] 功能测试用例通过率 ≥ 95%
- [ ] 边界场景测试用例通过率 ≥ 90%

### 8.2 性能验收

- [ ] P95延迟（单场景） < 200ms
- [ ] P95延迟（多场景） < 500ms
- [ ] P99延迟（单场景） < 500ms
- [ ] P99延迟（多场景） < 1000ms
- [ ] 吞吐量 > 500 QPS
- [ ] 无内存泄漏

### 8.3 准确率验收

- [ ] API召回Top-3准确率 ≥ 90%
- [ ] 工具召回Top-3准确率 ≥ 85%
- [ ] Agent选择准确率 ≥ 90%
- [ ] 参数映射准确率 ≥ 95%
- [ ] 依赖识别准确率 ≥ 92%

### 8.4 可观测性验收

- [ ] 所有关键环节已埋点
- [ ] 监控大盘已搭建
- [ ] 告警规则已配置
- [ ] 日志规范已落实

### 8.5 文档验收

- [ ] 技术设计文档已完成
- [ ] API接口文档已完成
- [ ] 运维手册已完成
- [ ] 开发者文档已完成

---

## 9. 附录

### 9.1 参考文档

- [AI中台整体方案](../md/aicommon.md)
- [感知输入模块需求文档](./01_perception_module_requirements.md)

### 9.2 术语表

| 术语 | 英文 | 说明 |
|------|------|------|
| 任务规划 | Task Planning | 第二阶段模块，负责生成执行计划 |
| 执行计划 | Execution Plan | 包含任务序列的结构化计划 |
| 全局规划 | Global Planning | 场景编排、依赖分析等宏观规划 |
| 单点规划 | Local Planning | MCP工具/A2A Agent召回等微观规划 |
| MCP工具 | MCP Tool | 通过MCP网关封装的API和工具 |
| A2A Agent | Agent-to-Agent | 使用A2A协议通信的Agent |
| 召回 | Recall | 从候选集中检索出相关项 |
| 降级 | Fallback | 主方案失败时的备选方案 |
| 动态调整 | Dynamic Adjustment | 运行时根据反馈调整计划 |
| 公共任务 | Shared Task | 被多个场景复用的任务 |

### 9.3 技术栈

| 组件 | 技术选型 | 版本要求 | 地址账号密码 |
|------|----------|----------|--------------|
| 开发语言 | Python | ≥ 3.9 | / |
| Web框架 | FastAPI | ≥ 0.100.0 | / |
| LLM SDK | OpenAI | 最新版 | base_url=https://api.poe.com/v1 api_key=G7VW-c1iJ-ZhDLlvDLeSp19YnKy_75Ros2_N_6ooY6w model=gemini-3-pro |
| 向量数据库 | Milvus | ≥ 2.3 | ip=192.168.33.10:19530 username=root password=Milvus |
| 元数据存储 | MySQL | ≥ 5.7 | ip=192.168.33.10:3306 database=huawei_mall username=root password=123456 |
| 缓存 | Redis | ≥ 6.0 | ip=192.168.33.10:6379 password=123456 |

### 9.4 开发排期（参考）

| 阶段 | 内容 | 工作量（人天） |
|------|------|----------------|
| 需求评审 | 需求澄清和确认 | 2 |
| 技术设计 | 详细设计和评审 | 4 |
| 开发实现 | 编码和自测 | 20 |
| 联调测试 | 集成测试 | 6 |
| 性能优化 | 压测和优化 | 4 |
| 上线准备 | 文档和培训 | 2 |
| **总计** | | **38人天** |

### 9.5 风险评估

| 风险项 | 影响 | 概率 | 应对措施 |
|--------|------|------|----------|
| MCP工具召回准确率不达标 | 高 | 中 | 优化召回算法，增强语义匹配 |
| 性能不达标 | 中 | 中 | 优化查询，增加缓存，并行召回 |
| 元数据不完善 | 高 | 高 | 建立MCP工具/A2A Agent注册规范 |
| 动态调整复杂度高 | 中 | 中 | 简化调整策略，分阶段实现 |
| 依赖识别准确率低 | 中 | 中 | 增强依赖分析算法，人工标注 |
| MCP网关稳定性 | 高 | 低 | 建立监控告警，准备降级方案 |
| A2A协议兼容性 | 中 | 中 | 定义统一的A2A协议规范 |

---

## 审批记录

| 角色 | 姓名 | 审批意见 | 日期 |
|------|------|----------|------|
| 需求方 | | | |
| 产品经理 | | | |
| 技术负责人 | | | |
| 架构师 | | | |
| 测试负责人 | | | |

---

**文档结束**
