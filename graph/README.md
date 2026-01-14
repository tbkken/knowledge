# 华为产品知识图谱系统

基于Neo4j的华为产品知识图谱构建与查询系统，实现了产品的多维度关联分析、智能推荐等功能。

## 项目结构

```
graph/
├── md/
│   └── knowledge_graph_solution.md  # 详细技术方案文档
├── src/                             # 核心代码
│   ├── config.py                    # 配置文件
│   ├── data_processor.py            # 数据预处理
│   ├── graph_builder.py             # 图谱构建
│   ├── graph_query.py               # 图谱查询
│   └── graph_visualizer.py          # 图谱可视化
├── scripts/                         # 执行脚本
│   ├── create_database.py           # 创建数据库
│   ├── test_connection.py           # 测试连接
│   ├── build_graph.py               # 构建图谱
│   └── query_examples.py            # 查询示例
├── api/                             # REST API
│   └── app.py                       # Flask应用
└── output/                          # 输出文件
    ├── graph_statistics.json        # 图谱统计信息
    └── visualizations/              # 可视化文件
```

## 已完成功能

### ✅ 图谱构建
- **1,227个节点**：产品(1200)、类别(8)、品牌(1)、价格区间(6)、评分等级(5)、存储容量(7)
- **202,357个关系**：
  - 相似产品关系：74,174条
  - 竞品关系：122,250条
  - 产品-类别关系：1,200条
  - 产品-品牌关系：1,200条
  - 价格区间关系：1,200条
  - 评分等级关系：1,125条
  - 存储容量关系：1,200条
  - 品牌-类别关系：8条

### ✅ 查询功能
1. **基础查询**
   - 根据ID查询产品
   - 按类别查询产品
   - 按价格区间查询
   - 关键词搜索

2. **推荐查询**
   - 相似产品推荐（基于价格和评分相似度）
   - 竞品推荐
   - 综合推荐（相似+竞品）

3. **排行榜查询**
   - 高评分产品Top N
   - 热销产品Top N
   - 支持按类别筛选

4. **统计分析**
   - 类别统计（产品数、平均价格、平均评分、总销量）
   - 价格区间分布

## 快速开始

### 1. 环境配置

已安装依赖：
```bash
neo4j==6.1.0
pandas>=2.0.0
openpyxl>=3.0.0
pyvis>=0.3.0
flask>=3.0.0
networkx>=3.0
```

### 2. Neo4j配置

**连接信息：**
- URI: bolt://192.168.33.10:7687
- 用户名: neo4j
- 密码: 12345678
- 数据库: neo4j（社区版默认数据库）

**访问Neo4j浏览器：**
```
http://192.168.33.10:7474
```

### 3. 构建图谱

图谱已成功构建！如需重新构建：

```bash
cd graph/scripts
python build_graph.py
```

### 4. 查询示例

运行查询示例脚本：

```bash
cd graph/scripts
python query_examples.py
```

### 5. 启动API服务

```bash
cd graph/api
python app.py
```

API将运行在 http://localhost:5000

## API接口

### 产品相关
- `GET /api/products/<product_id>` - 获取产品详情
- `GET /api/products/category/<category>?limit=10` - 按类别查询产品
- `GET /api/products/search?keyword=Mate&limit=20` - 搜索产品
- `GET /api/products/<product_id>/similar?limit=5` - 获取相似产品
- `GET /api/products/<product_id>/recommend?limit=5` - 产品推荐

### 排行榜
- `GET /api/products/top-rated?category=手机&limit=10` - 高评分产品
- `GET /api/products/hot?category=手机&limit=10` - 热销产品

### 统计分析
- `GET /api/statistics/categories` - 类别统计
- `GET /api/statistics/price-ranges` - 价格区间分布

## Cypher查询示例

### 查询某个产品的所有关系
```cypher
MATCH (p:Product {product_id: 1})-[r]-(related)
RETURN p, r, related
```

### 查询手机类别的高评分产品
```cypher
MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category {name: '手机'})
WHERE p.rating >= 4.8
RETURN p
ORDER BY p.rating DESC, p.sales_count DESC
LIMIT 10
```

### 查询相似产品
```cypher
MATCH (p:Product {product_id: 1})-[s:SIMILAR_TO]->(similar:Product)
RETURN similar, s.similarity_score AS score
ORDER BY score DESC
LIMIT 5
```

### 查询竞品
```cypher
MATCH (p:Product {product_id: 1})-[:COMPETES_WITH]->(competitor:Product)
RETURN competitor
ORDER BY competitor.rating DESC
LIMIT 10
```

### 价格区间统计
```cypher
MATCH (pr:PriceRange)<-[:IN_PRICE_RANGE]-(p:Product)
WITH pr, count(p) AS product_count
RETURN pr.range_name, product_count
ORDER BY pr.min_price
```

## 图谱特性

### 实体类型
1. **Product（产品）** - 1200个
   - 属性：product_id, name, price, stock, sales_count, rating, storage, model, created_at, updated_at

2. **Category（类别）** - 8个
   - 手机、耳机、音箱、手表、平板、笔记本、路由器、智慧屏

3. **Brand（品牌）** - 1个
   - 华为

4. **PriceRange（价格区间）** - 6个
   - 入门级(0-2000)、经济型(2000-4000)、中端(4000-6000)
   - 中高端(6000-8000)、高端(8000-10000)、旗舰级(10000+)

5. **RatingLevel（评分等级）** - 5个
   - 优秀(4.5-5.0)、良好(4.0-4.5)、中等(3.5-4.0)
   - 一般(3.0-3.5)、较差(0-3.0)

6. **Storage（存储容量）** - 7个
   - 128GB, 256GB, 512GB, 1TB等

### 关系类型
1. **BELONGS_TO_CATEGORY** - 产品属于类别
2. **PRODUCED_BY** - 产品由品牌生产
3. **IN_PRICE_RANGE** - 产品属于价格区间
4. **HAS_RATING_LEVEL** - 产品具有评分等级
5. **HAS_STORAGE** - 产品具有存储容量
6. **SIMILAR_TO** - 相似产品（带相似度分数）
7. **COMPETES_WITH** - 竞品关系
8. **HAS_CATEGORY** - 品牌-类别关系

### 相似度算法
相似产品通过以下规则计算：
- 同类别产品
- 价格差异 < 1000元
- 评分差异 < 0.5
- 相似度分数 = 1.0 - 价格差异权重(0.6) - 评分差异权重(0.4)
- 仅保留相似度 > 0.6 的关系

## 可视化

系统支持图谱可视化，可以生成：
1. 产品关系网络图
2. 类别概览图

使用方法：
```python
from graph_visualizer import GraphVisualizer

visualizer = GraphVisualizer()
# 可视化某个产品的关系网络
visualizer.visualize_product_network(product_id=1, depth=2, output_file="product_1.html")
# 可视化类别概览
visualizer.visualize_category_overview(output_file="categories.html")
visualizer.close()
```

## 统计数据

### 类别分布
- **手机**：250个产品，平均价格7670元，总销量5,847,817
- **耳机**：250个产品，平均价格554元，总销量6,399,003
- **手表**：150个产品，平均价格3658元，总销量4,025,993
- **音箱**：150个产品，平均价格1250元，总销量3,815,556
- **平板**：100个产品，平均价格4526元，总销量2,723,816
- **笔记本**：100个产品，平均价格10359元，总销量2,429,243
- **路由器**：100个产品，平均价格1655元，总销量2,707,314
- **智慧屏**：100个产品，平均价格15690元，总销量2,482,842

### 价格区间分布
- 入门级(0-2000元)：494个产品
- 经济型(2000-4000元)：181个产品
- 中端(4000-6000元)：170个产品
- 中高端(6000-8000元)：93个产品
- 高端(8000-10000元)：69个产品
- 旗舰级(10000元以上)：193个产品

## 注意事项

1. **编码问题**：Windows控制台可能无法正确显示部分中文字符，这是系统编码问题，不影响实际功能

2. **数据库版本**：当前使用Neo4j社区版，只支持单个数据库

3. **性能优化**：
   - 已创建必要的索引和约束
   - 大数据量查询建议使用LIMIT限制结果数量
   - 复杂查询可使用PROFILE分析性能

4. **数据更新**：如需重新构建图谱，会清空现有数据

## 下一步扩展

可以考虑以下扩展方向：

1. **用户行为图谱**：加入用户浏览、购买、收藏等行为数据
2. **时间序列分析**：分析产品价格、销量的时间变化
3. **图算法应用**：PageRank、社区发现、路径分析等
4. **深度学习推荐**：基于图神经网络的推荐系统
5. **实时更新**：Kafka + Neo4j实时数据流
6. **前端界面**：可视化交互界面

## 技术支持

详细技术方案请参考：`graph/md/knowledge_graph_solution.md`

## 作者

Created by Claude Code - 2026-01-13
