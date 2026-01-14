# 感知输入模块 (Perception Module)

AI中台能力的第一阶段模块，负责将用户的自然语言输入转换为明确、无歧义、结构化的场景执行请求。

## 核心功能

- **语义理解**：将自然语言转换为机器可理解的结构化数据
- **质量保证**：在进入任务规划前完成所有语义和业务层校验
- **上下文感知**：结合会话历史和用户画像，提供个性化理解
- **鲁棒性保证**：通过澄清机制确保理解准确性

## 技术架构

```
perception_module/
├── models/           # 数据模型
│   ├── blackboard.py    # 会话状态
│   ├── user_profile.py  # 用户画像
│   ├── scenario.py      # 场景配置
│   └── perception.py    # 输入输出协议
├── services/         # 外部服务客户端
│   ├── redis_client.py  # 会话存储
│   ├── mysql_client.py  # 用户画像
│   ├── neo4j_client.py  # 知识图谱
│   └── llm_client.py    # 大模型
├── processors/       # 处理器
│   ├── preprocessor.py     # 输入预处理
│   ├── context_loader.py   # 上下文装载
│   ├── nlu.py              # 意图识别与槽位提取
│   ├── entity_linker.py    # 实体对齐
│   └── validator.py        # 业务校验与澄清
├── core/             # 核心模块
│   ├── config.py       # 配置管理
│   └── pipeline.py     # 主流程编排
├── api/              # API接口
│   └── main.py         # FastAPI应用
└── config/           # 配置文件
    ├── config.yaml     # 主配置
    └── scenarios/      # 场景配置
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

编辑 `config/config.yaml` 文件，配置Redis、MySQL、Neo4j和LLM连接信息。

### 3. 启动服务

```bash
cd perception_module
python -m api.main
```

或使用uvicorn：

```bash
uvicorn perception_module.api.main:app --host 0.0.0.0 --port 8000
```

### 4. 测试API

```bash
curl -X POST "http://localhost:8000/api/v1/perception/process" \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_001",
    "session_id": "sess_001",
    "user_id": "user_12345",
    "input": {
      "modality": "text",
      "content": {
        "text": "我想了解华为 X7 的参数"
      }
    }
  }'
```

## 配置说明

### 主配置 (config.yaml)

```yaml
# Redis配置 - 会话存储
redis:
  host: 192.168.33.10
  port: 6379
  password: "123456"
  db: 0

# MySQL配置 - 用户画像
mysql:
  host: 192.168.33.10
  port: 3306
  user: root
  password: "123456"
  database: huawei_mall

# Neo4j配置 - 知识图谱
neo4j:
  uri: bolt://192.168.33.10:7687
  user: neo4j
  password: "12345678"
  database: vmall

# LLM配置
llm:
  base_url: https://api.poe.com/v1
  api_key: YOUR_API_KEY
  model: gemini-3-pro
  timeout: 5

# 感知模块配置
perception:
  confidence_threshold: 0.7
  fuzzy_match_threshold: 0.8
  max_clarification_per_session: 3
  max_clarification_per_slot: 2
```

### 场景配置 (scenarios/*.json)

场景配置定义了系统支持的业务场景、槽位定义和业务规则。示例：

```json
{
  "scenario_id": "phone_price_comparison",
  "name": "手机比价",
  "description": "查询特定手机型号在各大电商平台的价格",
  "slots": [
    {
      "name": "product_model",
      "type": "entity_mobile_phone",
      "required": true,
      "prompt_on_missing": "请问您具体想对比哪款手机的价格？"
    }
  ]
}
```

## 核心流程

1. **输入预处理**：安全检查、文本标准化、速率限制
2. **上下文装载**：加载会话状态、用户画像、Speech Act判断
3. **意图识别**：识别用户意图，支持多意图拆解
4. **槽位提取**：从用户输入、上下文、画像中提取槽位
5. **实体对齐**：在知识图谱中查询，标准化实体ID
6. **业务校验**：检查完整性和业务规则，触发澄清
7. **输出结果**：生成标准化的执行计划

## API文档

### POST /api/v1/perception/process

处理感知输入请求。

**请求体**：

```json
{
  "request_id": "req_20260109_001",
  "session_id": "sess_001",
  "user_id": "user_12345",
  "input": {
    "modality": "text",
    "content": {
      "text": "我想了解华为 X7 的参数"
    }
  }
}
```

**响应**：

```json
{
  "request_id": "req_20260109_001",
  "session_id": "sess_001",
  "user_id": "user_12345",
  "status": "READY",
  "execution_plan": [
    {
      "sequence": 1,
      "scenario_id": "product_spec_query",
      "scenario_name": "商品参数查询",
      "slots": {
        "product_model": "HUAWEI_Mate_X7_PRO"
      }
    }
  ],
  "trace": {
    "perception_latency_ms": 245,
    "llm_calls": 2,
    "kg_queries": 1
  }
}
```

## 性能指标

- P95延迟: < 500ms
- P99延迟: < 1000ms
- 吞吐量: > 1000 QPS
- 意图识别准确率: ≥ 95%
- 槽位提取准确率: ≥ 90%

## 开发指南

### 添加新场景

1. 在 `config/scenarios/` 下创建场景配置JSON文件
2. 定义场景ID、名称、槽位和业务规则
3. 重启服务或调用热更新接口

### 扩展处理器

继承对应的基类并实现自定义逻辑：

```python
from perception_module.processors import NLUProcessor

class CustomNLUProcessor(NLUProcessor):
    def process(self, user_input, blackboard, user_profile):
        # 自定义逻辑
        pass
```

## 故障排查

### 常见问题

1. **Redis连接失败**：检查Redis服务是否启动，配置是否正确
2. **LLM调用超时**：检查网络连接，调整timeout配置
3. **知识图谱查询失败**：检查Neo4j服务状态和数据完整性

### 日志

日志文件位置：`logs/perception.log`

查看实时日志：

```bash
tail -f logs/perception.log
```

## 许可证

内部项目，版权所有。

## 联系方式

- 项目负责人：AI Platform Team
- 技术支持：ai-platform@company.com
