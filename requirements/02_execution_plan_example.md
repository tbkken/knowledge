# 任务规划模块 - 完整ExecutionPlan示例

## 用户输入场景

**用户输入**："我想了解华为 X7 的参数和价格，看看有什么优惠，还有哪里有货"

**识别出的场景**：
1. product_spec_query（商品参数查询）
2. phone_price_comparison（手机比价）
3. promotion_query（促销活动查询）
4. stock_query（库存查询）

---

## 完整的ExecutionPlan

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
      "task_id": "task_000",
      "sequence": 0,
      "task_type": "mcp_tool_call",
      "scenario_id": "common",
      "scenario_name": "公共任务",
      "description": "获取商品基本信息（公共任务，被所有场景复用）",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.huawei_mall.get_product_basic_info",
        "tool_name": "获取商品基本信息",
        "mcp_config": {
          "server": "huawei_mall_mcp_server",
          "method": "tools/call",
          "tool_name": "get_product_basic_info"
        }
      },

      "input_params": {
        "product_model": "华为 X7"
      },

      "param_binding": {
        "product_model": {
          "source": "scenario_slot",
          "slot_name": "product_model",
          "transform": null
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "product_id": "string",
          "product_name": "string",
          "brand": "string",
          "category": "string"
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
          "fallback_tool_id": "mcp.third_party.get_product_info"
        }
      },

      "priority": 10,
      "optional": false,
      "is_shared": true
    },

    {
      "task_id": "task_001",
      "sequence": 1,
      "task_type": "mcp_tool_call",
      "scenario_id": "product_spec_query",
      "scenario_name": "商品参数查询",
      "description": "获取商品详细参数",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.huawei_mall.get_product_specs",
        "tool_name": "获取商品详细参数",
        "mcp_config": {
          "server": "huawei_mall_mcp_server",
          "method": "tools/call",
          "tool_name": "get_product_specs"
        }
      },

      "input_params": {
        "product_id": null,
        "fields": ["screen", "camera", "battery", "processor", "memory", "storage"]
      },

      "param_binding": {
        "product_id": {
          "source": "task_output",
          "task_id": "task_000",
          "output_field": "product_id",
          "required": true
        },
        "fields": {
          "source": "default_value",
          "required": false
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
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": true,
          "fallback_tool_id": "mcp.third_party.product_details"
        }
      },

      "priority": 9,
      "optional": false,
      "is_shared": false
    },

    {
      "task_id": "task_002",
      "sequence": 2,
      "task_type": "mcp_tool_call",
      "scenario_id": "phone_price_comparison",
      "scenario_name": "手机比价",
      "description": "获取京东价格",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.jd.get_product_price",
        "tool_name": "获取京东商品价格",
        "mcp_config": {
          "server": "ecommerce_mcp_server",
          "method": "tools/call",
          "tool_name": "jd_get_price"
        }
      },

      "input_params": {
        "product_id": null
      },

      "param_binding": {
        "product_id": {
          "source": "task_output",
          "task_id": "task_000",
          "output_field": "product_id",
          "required": true
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "platform": "string",
          "price": "number",
          "url": "string",
          "in_stock": "boolean"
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
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": false
        }
      },

      "priority": 10,
      "optional": true,
      "is_shared": false
    },

    {
      "task_id": "task_003",
      "sequence": 3,
      "task_type": "mcp_tool_call",
      "scenario_id": "phone_price_comparison",
      "scenario_name": "手机比价",
      "description": "获取天猫价格",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.tmall.get_product_price",
        "tool_name": "获取天猫商品价格",
        "mcp_config": {
          "server": "ecommerce_mcp_server",
          "method": "tools/call",
          "tool_name": "tmall_get_price"
        }
      },

      "input_params": {
        "product_id": null
      },

      "param_binding": {
        "product_id": {
          "source": "task_output",
          "task_id": "task_000",
          "output_field": "product_id",
          "required": true
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "platform": "string",
          "price": "number",
          "url": "string",
          "in_stock": "boolean"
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
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": false
        }
      },

      "priority": 10,
      "optional": true,
      "is_shared": false
    },

    {
      "task_id": "task_004",
      "sequence": 4,
      "task_type": "mcp_tool_call",
      "scenario_id": "phone_price_comparison",
      "scenario_name": "手机比价",
      "description": "获取拼多多价格",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.pdd.get_product_price",
        "tool_name": "获取拼多多商品价格",
        "mcp_config": {
          "server": "ecommerce_mcp_server",
          "method": "tools/call",
          "tool_name": "pdd_get_price"
        }
      },

      "input_params": {
        "product_id": null
      },

      "param_binding": {
        "product_id": {
          "source": "task_output",
          "task_id": "task_000",
          "output_field": "product_id",
          "required": true
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "platform": "string",
          "price": "number",
          "url": "string",
          "in_stock": "boolean"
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
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": false
        }
      },

      "priority": 10,
      "optional": true,
      "is_shared": false
    },

    {
      "task_id": "task_005",
      "sequence": 5,
      "task_type": "mcp_tool_call",
      "scenario_id": "phone_price_comparison",
      "scenario_name": "手机比价",
      "description": "价格对比分析",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.price_analyzer.compare",
        "tool_name": "价格对比分析工具",
        "mcp_config": {
          "server": "analytics_mcp_server",
          "method": "tools/call",
          "tool_name": "compare_prices"
        }
      },

      "input_params": {
        "prices": null
      },

      "param_binding": {
        "prices": {
          "source": "tasks_output",
          "task_ids": ["task_002", "task_003", "task_004"],
          "aggregate_method": "collect_array",
          "required": true
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "lowest_price": "number",
          "best_platform": "string",
          "price_comparison": "array",
          "recommendation": "string"
        }
      },

      "dependencies": [
        {
          "task_id": "task_002",
          "dependency_type": "weak",
          "wait_for_completion": true,
          "failure_handling": "continue"
        },
        {
          "task_id": "task_003",
          "dependency_type": "weak",
          "wait_for_completion": true,
          "failure_handling": "continue"
        },
        {
          "task_id": "task_004",
          "dependency_type": "weak",
          "wait_for_completion": true,
          "failure_handling": "continue"
        }
      ],

      "execution_config": {
        "timeout_ms": 2000,
        "retry_policy": {
          "max_attempts": 1,
          "backoff_strategy": "fixed",
          "retry_on": ["timeout"]
        },
        "fallback_strategy": {
          "enabled": false
        }
      },

      "priority": 8,
      "optional": false,
      "is_shared": false
    },

    {
      "task_id": "task_006",
      "sequence": 6,
      "task_type": "mcp_tool_call",
      "scenario_id": "promotion_query",
      "scenario_name": "促销活动查询",
      "description": "获取促销活动",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.huawei_mall.get_promotions",
        "tool_name": "获取促销活动",
        "mcp_config": {
          "server": "huawei_mall_mcp_server",
          "method": "tools/call",
          "tool_name": "get_promotions"
        }
      },

      "input_params": {
        "product_id": null,
        "promotion_type": "all"
      },

      "param_binding": {
        "product_id": {
          "source": "task_output",
          "task_id": "task_000",
          "output_field": "product_id",
          "required": true
        },
        "promotion_type": {
          "source": "scenario_slot",
          "slot_name": "promotion_type",
          "default_value": "all",
          "required": false
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "promotions": "array"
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
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": true,
          "fallback_tool_id": "mcp.promotion_service.query"
        }
      },

      "priority": 7,
      "optional": true,
      "is_shared": false
    },

    {
      "task_id": "task_007",
      "sequence": 7,
      "task_type": "mcp_tool_call",
      "scenario_id": "stock_query",
      "scenario_name": "库存查询",
      "description": "查询库存",

      "target": {
        "type": "mcp_tool",
        "tool_id": "mcp.huawei_mall.get_stock",
        "tool_name": "查询商品库存",
        "mcp_config": {
          "server": "huawei_mall_mcp_server",
          "method": "tools/call",
          "tool_name": "get_stock"
        }
      },

      "input_params": {
        "product_id": null,
        "platform": null
      },

      "param_binding": {
        "product_id": {
          "source": "task_output",
          "task_id": "task_000",
          "output_field": "product_id",
          "required": true
        },
        "platform": {
          "source": "user_profile",
          "field": "preferences.default_platforms",
          "default_value": ["JD", "TMALL", "PDD"],
          "required": false
        }
      },

      "expected_output": {
        "type": "json",
        "schema": {
          "stock_info": "array"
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
        "retry_policy": {
          "max_attempts": 2,
          "backoff_strategy": "exponential",
          "retry_on": ["timeout", "5xx_error"]
        },
        "fallback_strategy": {
          "enabled": true,
          "fallback_tool_id": "mcp.inventory_service.check"
        }
      },

      "priority": 8,
      "optional": true,
      "is_shared": false
    }
  ],

  "global_config": {
    "execution_mode": "sequential",
    "timeout_ms": 30000,
    "stop_on_first_error": false
  },

  "adjustment_history": [],

  "metadata": {
    "planning_latency_ms": 280,
    "mcp_tool_recall_count": 10,
    "a2a_agent_recall_count": 0,
    "knowledge_query_count": 2,
    "total_tasks": 8,
    "shared_tasks": 1,
    "scenarios_count": 4
  }
}
```

---

## 任务执行流程图

```
Task 0 (公共任务): 获取商品基本信息
  └─> 输出: product_id, product_name, brand, category
      │
      ├─> Task 1 (场景1): 获取商品详细参数
      │   └─> 依赖: Task 0.product_id
      │
      ├─> Task 2 (场景2): 获取京东价格
      │   └─> 依赖: Task 0.product_id
      │
      ├─> Task 3 (场景2): 获取天猫价格
      │   └─> 依赖: Task 0.product_id
      │
      ├─> Task 4 (场景2): 获取拼多多价格
      │   └─> 依赖: Task 0.product_id
      │   │
      │   └─> Task 5 (场景2): 价格对比分析
      │       └─> 依赖: Task 2, 3, 4的输出
      │
      ├─> Task 6 (场景3): 获取促销活动
      │   └─> 依赖: Task 0.product_id
      │
      └─> Task 7 (场景4): 查询库存
          └─> 依赖: Task 0.product_id
```

---

## 关键特性说明

### 1. 公共任务 (Task 0)
- **is_shared: true** 标识为公共任务
- 被所有场景复用，只执行一次
- 所有其他任务都依赖它的输出

### 2. 任务类型 (task_type)
- **mcp_tool_call**: 调用MCP工具
- **a2a_agent_call**: 调用A2A Agent（本示例未使用）

### 3. 依赖关系 (dependencies)
- **strong**: 强依赖，前置任务失败则跳过当前任务
- **weak**: 弱依赖，前置任务失败当前任务仍可执行

### 4. 参数绑定 (param_binding)
- **task_output**: 从其他任务的输出获取
- **tasks_output**: 从多个任务的输出聚合
- **scenario_slot**: 从场景槽位获取
- **user_profile**: 从用户画像获取
- **default_value**: 使用默认值

### 5. 任务优先级 (priority)
- 1-10分值，值越高优先级越高
- 公共任务优先级最高（10）

### 6. 可选任务 (optional)
- true: 失败后可跳过
- false: 失败后根据failure_handling处理

---

## 执行顺序

1. **Task 0** (sequence=0, 公共任务)
2. **Task 1** (sequence=1, 场景1)
3. **Task 2** (sequence=2, 场景2-子任务1)
4. **Task 3** (sequence=3, 场景2-子任务2)
5. **Task 4** (sequence=4, 场景2-子任务3)
6. **Task 5** (sequence=5, 场景2-子任务4)
7. **Task 6** (sequence=6, 场景3)
8. **Task 7** (sequence=7, 场景4)

---

## 总结

这个ExecutionPlan示例展示了：
- ✅ 1个用户输入 → 4个场景
- ✅ 1个公共任务（Task 0），被所有场景复用
- ✅ 场景2拆分为5个任务（Task 2-5），体现多任务协同
- ✅ 清晰的依赖关系和参数传递
- ✅ 完整的降级和容错配置
- ✅ 所有工具调用通过MCP网关
