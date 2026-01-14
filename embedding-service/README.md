# BGE Embedding Service

BGE (BAAI General Embedding) 文本向量化服务

## 安装

```bash
pip install -r requirements.txt
```

## 运行

```bash
python app.py
```

服务将在 http://localhost:5000 启动

## API 文档

启动后访问 http://localhost:5000/docs 查看 API 文档

## 使用示例

```python
import requests

# 批量向量化
response = requests.post('http://localhost:5000/embed', json={
    'texts': ['华为手机', '苹果电脑'],
    'normalize': True
})

# 查询向量化
response = requests.post('http://localhost:5000/embed/query', params={
    'text': '手机充电快'
})
```

## 模型说明

使用 BAAI/bge-base-zh-v1.5 模型
- 向量维度：768
- 支持中文
- 性能与效果平衡
