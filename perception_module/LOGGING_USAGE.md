# Perception Module 日志使用指南

## ✅ 自动日志配置

perception_module已经配置了**自动日志系统**，无论如何启动模块，都会自动打印日志。

---

## 📁 日志文件位置

```
knowledge/
├── logs/
│   └── perception_module.log  ← 日志文件（自动创建）
└── perception_module/
    └── ...
```

**日志文件**: `logs/perception_module.log`

- 自动创建`logs`目录
- 使用固定文件名，便于查找
- 每次启动会追加到同一个文件

---

## 🚀 使用方法

### 方法1: 直接运行example.py

```bash
python -m perception_module.example
```

**结果**:
- ✅ 控制台显示INFO级别日志
- ✅ 日志自动写入`logs/perception_module.log`

### 方法2: 在代码中导入

```python
from perception_module import PerceptionPipeline, Config

# 日志已自动配置，无需额外设置
pipeline = PerceptionPipeline(Config())
```

**结果**:
- ✅ 日志自动配置
- ✅ 所有操作都会记录日志

### 方法3: 使用测试脚本

```bash
python test_logs.py
```

---

## ⚙️ 配置日志级别

### 通过环境变量（推荐）

```bash
# Windows CMD
set PERCEPTION_LOG_LEVEL=DEBUG
python -m perception_module.example

# Windows PowerShell
$env:PERCEPTION_LOG_LEVEL="DEBUG"
python -m perception_module.example

# Linux/Mac
export PERCEPTION_LOG_LEVEL=DEBUG
python -m perception_module.example
```

**支持的级别**:
- `DEBUG` - 最详细（包含所有调试信息）
- `INFO` - 标准级别（推荐，默认）
- `WARNING` - 只显示警告和错误
- `ERROR` - 只显示错误
- `CRITICAL` - 只显示严重错误

### 通过代码配置

```python
from perception_module import logging_config

# 重新配置日志（在导入其他模块之前）
logging_config.setup_logging(
    log_level=logging.DEBUG,      # 日志级别
    log_to_file=True,              # 输出到文件
    log_to_console=True,           # 输出到控制台
    log_dir="logs",                # 日志目录
    log_filename="custom.log"      # 自定义文件名
)

# 然后导入其他模块
from perception_module import PerceptionPipeline
```

---

## 📊 查看日志

### 实时查看日志

```bash
# Windows
type logs\perception_module.log

# Linux/Mac
tail -f logs/perception_module.log
```

### 搜索特定模块日志

```bash
# 查看Pipeline日志
grep "\[Pipeline\]" logs/perception_module.log

# 查看LLM调用日志
grep "\[LLMClient\]" logs/perception_module.log

# 查看错误日志
grep "ERROR" logs/perception_module.log

# 查看某个session的所有日志
grep "session_id=example_session_001" logs/perception_module.log
```

### 分析性能

```bash
# 查看各阶段耗时
grep "completed.*duration" logs/perception_module.log

# 查看LLM token使用
grep "total_tokens" logs/perception_module.log

# 查看知识图谱查询次数
grep "kg_queries" logs/perception_module.log
```

---

## 🔧 高级配置

### 只在文件中记录详细日志，控制台只显示关键信息

```python
import logging
from perception_module import logging_config

# 文件使用DEBUG级别
logging_config.setup_logging(
    log_level=logging.DEBUG,
    log_to_file=True,
    log_to_console=False
)

# 单独配置控制台只显示WARNING以上
console = logging.StreamHandler()
console.setLevel(logging.WARNING)
logging.getLogger().addHandler(console)
```

### 按日期分割日志文件

```python
from perception_module import logging_config
from datetime import datetime

# 使用日期作为文件名
today = datetime.now().strftime("%Y%m%d")
logging_config.setup_logging(
    log_filename=f"perception_{today}.log"
)
```

### 禁用第三方库的详细日志

日志系统已自动配置，第三方库的日志级别被设置为WARNING，避免干扰：

```python
# 在logging_config.py中已配置
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
logging.getLogger('neo4j').setLevel(logging.WARNING)
logging.getLogger('openai').setLevel(logging.WARNING)
```

如需调整，可以在代码中修改：

```python
import logging

# 查看Neo4j的详细日志
logging.getLogger('neo4j').setLevel(logging.DEBUG)
```

---

## 📋 日志格式说明

```
2026-01-13 16:06:39,670 - perception_module.core.pipeline - INFO - [Pipeline] Stage 1: Input Preprocessing
│                       │                                    │      │
│                       │                                    │      └─ 日志消息
│                       │                                    └─ 日志级别
│                       └─ 模块名称
└─ 时间戳
```

---

## 🎯 典型应用场景

### 场景1: 调试问题

```bash
# 1. 设置DEBUG级别
export PERCEPTION_LOG_LEVEL=DEBUG

# 2. 运行程序
python -m perception_module.example

# 3. 查看详细日志
grep "\[NLU\]" logs/perception_module.log
```

### 场景2: 性能分析

```bash
# 查看各阶段耗时
grep "Stage.*completed" logs/perception_module.log | grep "duration"

# 输出示例:
# Stage 1 completed - success=True, duration=2ms
# Stage 2 completed - duration=39ms, history_turns=8
# Stage 3 completed - speech_act=request, duration=5698ms
# Stage 4 completed - scenarios_found=2, duration=38612ms
```

### 场景3: 追踪用户请求

```bash
# 根据request_id追踪完整流程
grep "request_id=example_123" logs/perception_module.log
```

### 场景4: 监控LLM调用

```bash
# 查看LLM调用统计
grep "\[LLMClient\].*success" logs/perception_module.log

# 输出示例:
# [LLMClient] LLM API call success - response_length=839, prompt_tokens=249, completion_tokens=120, total_tokens=369
```

---

## 🛠️ 故障排查

### 问题1: 没有生成日志文件

**检查**:
```bash
# 确认logs目录是否存在
ls -la logs/

# 确认是否有写入权限
touch logs/test.txt && rm logs/test.txt
```

**解决**: 如果没有权限，手动创建目录：
```bash
mkdir -p logs
```

### 问题2: 日志文件太大

**解决**: 定期清理或轮转日志
```bash
# 备份当前日志
mv logs/perception_module.log logs/perception_module_backup_$(date +%Y%m%d).log

# 或者只保留最近N行
tail -n 10000 logs/perception_module.log > logs/perception_module_recent.log
mv logs/perception_module_recent.log logs/perception_module.log
```

### 问题3: 控制台输出乱码（Windows）

**原因**: Windows终端编码问题

**解决**: 日志文件使用UTF-8编码，可以用文本编辑器打开：
```bash
# 使用记事本打开
notepad logs\perception_module.log

# 或使用VS Code
code logs\perception_module.log
```

---

## 📚 相关文档

- `LOGGING_ENHANCEMENT_REPORT.md` - 日志增强详细报告
- `perception_module/logging_config.py` - 日志配置源码
- `test_logs.py` - 日志测试脚本

---

## 🎉 总结

✅ **自动化**: 导入模块即自动配置日志，无需手动设置
✅ **灵活性**: 支持环境变量和代码两种配置方式
✅ **完整性**: 记录所有关键操作和性能指标
✅ **可追踪**: 通过request_id/session_id追踪完整流程
✅ **易分析**: 统一的标签格式便于搜索和过滤

现在你可以随时查看`logs/perception_module.log`来追踪和调试问题了！🎉
