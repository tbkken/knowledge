# 感知输入模块运行指南

## 快速开始

### 方式1：运行示例脚本（推荐用于测试）

```bash
# 从项目根目录运行
python -m perception_module.example
```

### 方式2：启动API服务

```bash
# 启动FastAPI服务
python perception_module/run.py

# 或使用uvicorn直接启动
uvicorn perception_module.api.main:app --host 0.0.0.0 --port 8000 --reload
```

API将运行在 http://localhost:8000
- 文档地址：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 依赖要求

### Python包（已安装）

```bash
pip install -r perception_module/requirements.txt
```

已安装的依赖：
- ✅ fastapi>=0.100.0
- ✅ uvicorn[standard]>=0.23.0
- ✅ pydantic>=2.0.0
- ✅ redis>=5.0.0
- ✅ pymysql>=1.1.0
- ✅ neo4j>=5.0.0
- ✅ openai>=1.0.0
- ✅ python-Levenshtein>=0.21.0
- ✅ PyYAML>=6.0.0

### 外部服务

#### 1. Neo4j 图数据库（已配置）✅
```yaml
uri: bolt://192.168.33.10:7687
user: neo4j
password: 12345678
database: neo4j
```

**状态**: ✅ 已配置并运行，包含1200+产品知识图谱

#### 2. Redis 缓存服务 ⚠️
```yaml
host: 192.168.33.10
port: 6379
password: 123456
```

**用途**: 会话存储和缓存
**状态**: ⚠️ 需要确认是否运行

检查Redis连接：
```bash
redis-cli -h 192.168.33.10 -p 6379 -a 123456 ping
```

#### 3. MySQL 数据库 ⚠️
```yaml
host: 192.168.33.10
port: 3306
user: root
password: 123456
database: huawei_mall
```

**用途**: 用户画像存储
**状态**: ⚠️ 数据库和表需要创建

**创建数据库和表**（如果需要）：

```sql
-- 创建数据库
CREATE DATABASE IF NOT EXISTS huawei_mall CHARACTER SET utf8mb4;

USE huawei_mall;

-- 创建用户表（用户画像）
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(64) PRIMARY KEY,
    username VARCHAR(100),
    age INT,
    gender ENUM('male', 'female', 'other'),
    location VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建用户偏好表
CREATE TABLE IF NOT EXISTS user_preferences (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(64),
    preferred_brands JSON,
    price_range_min INT,
    price_range_max INT,
    preferred_categories JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 插入测试用户
INSERT INTO users (user_id, username, age, gender, location) VALUES
('example_user_001', '测试用户', 28, 'male', '北京')
ON DUPLICATE KEY UPDATE username='测试用户';

INSERT INTO user_preferences (user_id, preferred_brands, price_range_min, price_range_max, preferred_categories) VALUES
('example_user_001', '["华为"]', 2000, 8000, '["手机", "笔记本"]')
ON DUPLICATE KEY UPDATE preferred_brands='["华为"]';
```

#### 4. LLM API服务 ⚠️
```yaml
base_url: https://api.poe.com/v1
api_key: G7VW-c1iJ-ZhDLlvDLeSp19YnKy_75Ros2_N_6ooY6w
model: gemini-3-pro
```

**状态**: ⚠️ 需要确认API密钥是否有效

## 当前运行状态

### 已成功运行 ✅
- 模块可以启动并接受输入
- Neo4j知识图谱查询正常
- 基础流程可以执行

### 遇到的问题

1. ❌ **MySQL连接失败** - 需要创建数据库和表
2. ❌ **代码Bug** - `dictionary changed size during iteration` 需要修复
3. ⚠️ **Redis状态未知** - 需要确认服务是否运行
4. ⚠️ **LLM API未测试** - 需要确认可用性

## 简化运行方案

如果不想配置所有外部服务，可以创建一个简化的测试脚本：

```python
# simple_test.py
"""
简化测试脚本 - 不依赖外部服务
"""
import sys
sys.path.insert(0, '.')

from perception_module.models import (
    PerceptionRequest,
    InputInfo,
    InputContent
)
from datetime import datetime

# 创建测试请求
request = PerceptionRequest(
    request_id=f"test_{datetime.now().timestamp()}",
    session_id="test_session",
    user_id="test_user",
    input=InputInfo(
        modality="text",
        content=InputContent(
            text="我想买华为手机"
        )
    )
)

print("请求创建成功:")
print(f"  用户输入: {request.input.content.text}")
print(f"  会话ID: {request.session_id}")
print(f"  请求ID: {request.request_id}")

# 注意：完整的处理需要 PerceptionPipeline，但需要所有外部服务
```

## 问题排查

### 1. 模块导入错误
```bash
ModuleNotFoundError: No module named 'perception_module'
```

**解决方案**：使用模块方式运行
```bash
python -m perception_module.example
```

### 2. Neo4j连接错误
```bash
Graph not found: vmall
```

**解决方案**：已修复配置文件，使用 `neo4j` 数据库

### 3. MySQL连接错误
```bash
Table 'huawei_mall.users' doesn't exist
```

**解决方案**：运行上面的SQL脚本创建数据库和表

### 4. Redis连接错误
```bash
Connection refused
```

**解决方案**：启动Redis服务或检查配置

### 5. 编码问题（Windows控制台）
```
UnicodeEncodeError: 'gbk' codec can't encode character
```

**解决方案**：
```bash
# 设置环境变量
set PYTHONIOENCODING=utf-8

# 或使用重定向
python -m perception_module.example > output.txt 2>&1
```

## API调用示例

如果API服务已启动，可以使用以下方式调用：

### 使用curl

```bash
curl -X POST http://localhost:8000/api/v1/perception \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "test_001",
    "session_id": "session_001",
    "user_id": "user_001",
    "input": {
      "modality": "text",
      "content": {
        "text": "我想买华为Mate 60"
      }
    }
  }'
```

### 使用Python requests

```python
import requests

url = "http://localhost:8000/api/v1/perception"
payload = {
    "request_id": "test_001",
    "session_id": "session_001",
    "user_id": "user_001",
    "input": {
        "modality": "text",
        "content": {
            "text": "我想买华为Mate 60"
        }
    }
}

response = requests.post(url, json=payload)
print(response.json())
```

## 下一步

1. ✅ **已完成**: Neo4j配置和知识图谱
2. ⏳ **待完成**: MySQL数据库创建
3. ⏳ **待检查**: Redis服务状态
4. ⏳ **待验证**: LLM API可用性
5. ⏳ **待修复**: 代码中的迭代bug

## 联系支持

如有问题，请检查：
- `perception_module/README.md` - 完整文档
- `perception_module/config/config.yaml` - 配置文件
- 日志输出 - 查看具体错误信息
