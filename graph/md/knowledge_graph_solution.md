# 华为产品知识图谱构建技术方案

## 一、项目概述

### 1.1 项目背景
基于华为产品数据集（1200条产品记录），构建知识图谱系统，实现产品信息的结构化存储、关联分析和智能查询。

### 1.2 数据概况
- **数据量**: 1200条产品记录
- **产品类别**: 手机、耳机、音箱、手表、平板、笔记本、路由器、智慧屏（8类）
- **数据字段**: product_id, product_name, category, brand, price, stock, sales_count, rating, created_at, updated_at

### 1.3 目标
- 构建多维度产品知识图谱
- 实现产品关联分析
- 支持复杂查询和推荐
- 提供可视化展示

---

## 二、系统架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                    应用层 (Application)                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  查询接口    │  │  可视化界面  │  │  推荐系统    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                          ▲
                          │
┌─────────────────────────────────────────────────────────┐
│                  业务逻辑层 (Service)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ 图谱构建     │  │  关系挖掘    │  │  查询服务    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                          ▲
                          │
┌─────────────────────────────────────────────────────────┐
│                  数据层 (Data Layer)                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Neo4j图库   │  │  数据预处理  │  │  Excel数据   │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 2.2 技术栈

| 层次 | 技术选型 | 版本 | 用途 |
|------|---------|------|------|
| 图数据库 | Neo4j | 5.x | 存储知识图谱 |
| 开发语言 | Python | 3.9+ | 核心开发语言 |
| 图谱驱动 | neo4j-driver | 5.x | 连接Neo4j |
| 数据处理 | pandas | 2.x | 数据清洗和转换 |
| 可视化 | Pyvis | 0.3.x | 图谱可视化 |
| Web框架 | Flask | 3.x | API接口 |
| 前端可视化 | D3.js/Echarts | - | 交互式图谱展示 |

---

## 三、知识图谱模型设计

### 3.1 实体类型 (Node Labels)

#### 1. Product (产品)
```cypher
(:Product {
    product_id: Integer,      // 产品ID
    name: String,             // 产品名称
    price: Integer,           // 价格
    stock: Integer,           // 库存
    sales_count: Integer,     // 销量
    rating: Float,            // 评分
    created_at: DateTime,     // 创建时间
    updated_at: DateTime      // 更新时间
})
```

#### 2. Category (类别)
```cypher
(:Category {
    name: String,             // 类别名称（手机、耳机等）
    product_count: Integer    // 该类别产品数量
})
```

#### 3. Brand (品牌)
```cypher
(:Brand {
    name: String,             // 品牌名称
    product_count: Integer    // 品牌产品数量
})
```

#### 4. PriceRange (价格区间)
```cypher
(:PriceRange {
    range_name: String,       // 区间名称（低端/中端/高端）
    min_price: Integer,       // 最低价格
    max_price: Integer        // 最高价格
})
```

#### 5. RatingLevel (评分等级)
```cypher
(:RatingLevel {
    level: String,            // 等级（优秀/良好/一般）
    min_rating: Float,        // 最低评分
    max_rating: Float         // 最高评分
})
```

#### 6. Storage (存储容量)
```cypher
(:Storage {
    capacity: String          // 存储容量（128GB/256GB/512GB/1TB）
})
```

### 3.2 关系类型 (Relationship Types)

#### 1. BELONGS_TO_CATEGORY (属于类别)
```cypher
(:Product)-[:BELONGS_TO_CATEGORY]->(:Category)
```

#### 2. PRODUCED_BY (生产品牌)
```cypher
(:Product)-[:PRODUCED_BY]->(:Brand)
```

#### 3. IN_PRICE_RANGE (价格区间)
```cypher
(:Product)-[:IN_PRICE_RANGE]->(:PriceRange)
```

#### 4. HAS_RATING_LEVEL (评分等级)
```cypher
(:Product)-[:HAS_RATING_LEVEL]->(:RatingLevel)
```

#### 5. HAS_STORAGE (存储容量)
```cypher
(:Product)-[:HAS_STORAGE]->(:Storage)
```

#### 6. SIMILAR_TO (相似产品)
```cypher
(:Product)-[:SIMILAR_TO {similarity_score: Float}]->(:Product)
```
相似度计算基于：同类别 + 价格相近 + 评分相近

#### 7. COMPETES_WITH (竞品关系)
```cypher
(:Product)-[:COMPETES_WITH]->(:Product)
```
同类别且价格区间相同的产品

#### 8. BRAND_HAS_CATEGORY (品牌-类别)
```cypher
(:Brand)-[:HAS_CATEGORY {product_count: Integer}]->(:Category)
```

### 3.3 图谱结构示例

```
        ┌──────────┐
        │   华为    │ Brand
        └─────┬────┘
              │ PRODUCED_BY
     ┌────────┼────────┐
     │        │        │
┌────▼───┐ ┌─▼──────┐ ┌▼────────┐
│ 产品1   │ │ 产品2  │ │ 产品3   │ Product
│ P60    │ │ Mate50 │ │ nova12  │
└────┬───┘ └───┬────┘ └───┬─────┘
     │         │          │
     │ BELONGS_TO_CATEGORY│
     ▼         ▼          ▼
┌─────────────────────────────┐
│          手机               │ Category
└─────────────────────────────┘
```

---

## 四、实现方案

### 4.1 环境准备

#### 1. 安装Neo4j

已经安装好，ip=192.168.33.10 port=7687 database=vmall username=neo4j password=12345678

#### 2. Python环境配置

```bash
# 安装依赖
pip install neo4j pandas openpyxl pyvis flask networkx
```

### 4.2 项目目录结构

```
knowledge/
├── graph/
│   ├── md/
│   │   └── knowledge_graph_solution.md  # 本文档
│   ├── src/
│   │   ├── __init__.py
│   │   ├── config.py              # 配置文件
│   │   ├── data_processor.py      # 数据预处理
│   │   ├── graph_builder.py       # 图谱构建
│   │   ├── graph_query.py         # 图谱查询
│   │   └── graph_visualizer.py    # 图谱可视化
│   ├── api/
│   │   ├── __init__.py
│   │   └── app.py                 # Flask API
│   ├── scripts/
│   │   ├── build_graph.py         # 构建脚本
│   │   └── query_examples.py      # 查询示例
│   └── output/
│       └── visualizations/        # 可视化输出
├── data.xlsx                       # 原始数据
└── requirements.txt                # 依赖清单
```

---

## 五、核心代码实现

### 5.1 配置文件 (config.py)

```python
"""
知识图谱配置文件
"""

class Neo4jConfig:
    """Neo4j数据库配置"""
    URI = "bolt://localhost:7687"
    USER = "neo4j"
    PASSWORD = "password123"
    DATABASE = "neo4j"

class GraphConfig:
    """图谱构建配置"""
    # 价格区间划分
    PRICE_RANGES = [
        {"name": "入门级", "min": 0, "max": 2000},
        {"name": "经济型", "min": 2000, "max": 4000},
        {"name": "中端", "min": 4000, "max": 6000},
        {"name": "中高端", "min": 6000, "max": 8000},
        {"name": "高端", "min": 8000, "max": 10000},
        {"name": "旗舰级", "min": 10000, "max": 999999}
    ]

    # 评分等级划分
    RATING_LEVELS = [
        {"level": "优秀", "min": 4.5, "max": 5.0},
        {"level": "良好", "min": 4.0, "max": 4.5},
        {"level": "中等", "min": 3.5, "max": 4.0},
        {"level": "一般", "min": 3.0, "max": 3.5},
        {"level": "较差", "min": 0.0, "max": 3.0}
    ]

    # 相似度计算阈值
    SIMILARITY_PRICE_THRESHOLD = 1000  # 价格差异阈值
    SIMILARITY_RATING_THRESHOLD = 0.5  # 评分差异阈值
```

### 5.2 数据处理器 (data_processor.py)

```python
"""
数据预处理模块
"""
import pandas as pd
import re
from typing import Dict, List

class DataProcessor:
    """数据预处理类"""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.df = None

    def load_data(self) -> pd.DataFrame:
        """加载Excel数据"""
        self.df = pd.read_excel(self.file_path)
        print(f"✓ 加载数据: {len(self.df)} 条记录")
        return self.df

    def clean_data(self) -> pd.DataFrame:
        """数据清洗"""
        # 删除重复记录
        before_count = len(self.df)
        self.df = self.df.drop_duplicates(subset=['product_id'])
        after_count = len(self.df)
        print(f"✓ 去重: 删除 {before_count - after_count} 条重复记录")

        # 处理缺失值
        self.df['rating'].fillna(self.df['rating'].mean(), inplace=True)
        self.df['stock'].fillna(0, inplace=True)

        # 数据类型转换
        self.df['product_id'] = self.df['product_id'].astype(int)
        self.df['price'] = self.df['price'].astype(int)
        self.df['stock'] = self.df['stock'].astype(int)
        self.df['sales_count'] = self.df['sales_count'].astype(int)
        self.df['rating'] = self.df['rating'].astype(float)

        print("✓ 数据清洗完成")
        return self.df

    def extract_storage(self, product_name: str) -> str:
        """从产品名称中提取存储容量"""
        storage_pattern = r'(\d+GB|\d+TB)'
        match = re.search(storage_pattern, product_name)
        return match.group(1) if match else "未知"

    def extract_model(self, product_name: str) -> str:
        """提取产品型号"""
        # 移除存储容量和颜色信息
        model = re.sub(r'\d+GB|\d+TB', '', product_name)
        model = re.sub(r'[黑白红蓝绿金银紫粉灰橙][色金银]*', '', model)
        return model.strip()

    def enrich_data(self) -> pd.DataFrame:
        """数据增强"""
        # 提取存储容量
        self.df['storage'] = self.df['product_name'].apply(self.extract_storage)

        # 提取产品型号
        self.df['model'] = self.df['product_name'].apply(self.extract_model)

        print("✓ 数据增强完成")
        return self.df

    def get_statistics(self) -> Dict:
        """获取数据统计信息"""
        stats = {
            'total_products': len(self.df),
            'categories': self.df['category'].nunique(),
            'brands': self.df['brand'].nunique(),
            'price_range': {
                'min': self.df['price'].min(),
                'max': self.df['price'].max(),
                'avg': self.df['price'].mean()
            },
            'rating_range': {
                'min': self.df['rating'].min(),
                'max': self.df['rating'].max(),
                'avg': self.df['rating'].mean()
            }
        }
        return stats

    def process(self) -> pd.DataFrame:
        """完整处理流程"""
        self.load_data()
        self.clean_data()
        self.enrich_data()
        return self.df
```

### 5.3 图谱构建器 (graph_builder.py)

```python
"""
知识图谱构建模块
"""
from neo4j import GraphDatabase
import pandas as pd
from typing import List, Dict
from config import Neo4jConfig, GraphConfig

class GraphBuilder:
    """知识图谱构建类"""

    def __init__(self):
        self.driver = GraphDatabase.driver(
            Neo4jConfig.URI,
            auth=(Neo4jConfig.USER, Neo4jConfig.PASSWORD)
        )

    def close(self):
        """关闭数据库连接"""
        self.driver.close()

    def clear_database(self):
        """清空数据库"""
        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("✓ 数据库已清空")

    def create_constraints(self):
        """创建约束和索引"""
        constraints = [
            "CREATE CONSTRAINT product_id IF NOT EXISTS FOR (p:Product) REQUIRE p.product_id IS UNIQUE",
            "CREATE CONSTRAINT category_name IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE",
            "CREATE CONSTRAINT brand_name IF NOT EXISTS FOR (b:Brand) REQUIRE b.name IS UNIQUE",
            "CREATE INDEX product_price IF NOT EXISTS FOR (p:Product) ON (p.price)",
            "CREATE INDEX product_rating IF NOT EXISTS FOR (p:Product) ON (p.rating)"
        ]

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                except Exception as e:
                    print(f"约束创建跳过: {e}")

        print("✓ 约束和索引创建完成")

    def create_products(self, df: pd.DataFrame):
        """创建产品节点"""
        query = """
        UNWIND $products AS product
        CREATE (p:Product {
            product_id: product.product_id,
            name: product.product_name,
            price: product.price,
            stock: product.stock,
            sales_count: product.sales_count,
            rating: product.rating,
            storage: product.storage,
            model: product.model,
            created_at: datetime(product.created_at),
            updated_at: datetime(product.updated_at)
        })
        """

        products = df.to_dict('records')

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, products=products)

        print(f"✓ 创建产品节点: {len(products)} 个")

    def create_categories(self, df: pd.DataFrame):
        """创建类别节点"""
        categories = df['category'].unique().tolist()

        query = """
        UNWIND $categories AS cat_name
        CREATE (c:Category {name: cat_name, product_count: 0})
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, categories=categories)

        print(f"✓ 创建类别节点: {len(categories)} 个")

    def create_brands(self, df: pd.DataFrame):
        """创建品牌节点"""
        brands = df['brand'].unique().tolist()

        query = """
        UNWIND $brands AS brand_name
        CREATE (b:Brand {name: brand_name, product_count: 0})
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, brands=brands)

        print(f"✓ 创建品牌节点: {len(brands)} 个")

    def create_price_ranges(self):
        """创建价格区间节点"""
        query = """
        UNWIND $ranges AS range
        CREATE (pr:PriceRange {
            range_name: range.name,
            min_price: range.min,
            max_price: range.max
        })
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, ranges=GraphConfig.PRICE_RANGES)

        print(f"✓ 创建价格区间节点: {len(GraphConfig.PRICE_RANGES)} 个")

    def create_rating_levels(self):
        """创建评分等级节点"""
        query = """
        UNWIND $levels AS level
        CREATE (rl:RatingLevel {
            level: level.level,
            min_rating: level.min,
            max_rating: level.max
        })
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, levels=GraphConfig.RATING_LEVELS)

        print(f"✓ 创建评分等级节点: {len(GraphConfig.RATING_LEVELS)} 个")

    def create_storage_nodes(self, df: pd.DataFrame):
        """创建存储容量节点"""
        storages = df['storage'].unique().tolist()

        query = """
        UNWIND $storages AS storage_name
        CREATE (s:Storage {capacity: storage_name})
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, storages=storages)

        print(f"✓ 创建存储容量节点: {len(storages)} 个")

    def create_product_category_relations(self):
        """创建产品-类别关系"""
        query = """
        MATCH (p:Product), (c:Category)
        WHERE p.name CONTAINS c.name OR c.name IN ['手机', '耳机', '音箱', '手表', '平板', '笔记本', '路由器', '智慧屏']
        WITH p, c
        WHERE (c.name = '手机' AND p.name =~ '.*(?i)(mate|nova|p\\d+).*') OR
              (c.name = '耳机' AND p.name =~ '.*(?i)(freebuds|earbuds).*') OR
              (c.name = '音箱' AND p.name =~ '.*(?i)(sound|音箱).*') OR
              (c.name = '手表' AND p.name =~ '.*(?i)(watch|手表).*') OR
              (c.name = '平板' AND p.name =~ '.*(?i)(matepad|平板).*') OR
              (c.name = '笔记本' AND p.name =~ '.*(?i)(matebook|笔记本).*') OR
              (c.name = '路由器' AND p.name =~ '.*(?i)(router|路由).*') OR
              (c.name = '智慧屏' AND p.name =~ '.*(?i)(vision|智慧屏).*')
        CREATE (p)-[:BELONGS_TO_CATEGORY]->(c)
        WITH c
        MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c)
        WITH c, count(p) AS cnt
        SET c.product_count = cnt
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            result = session.run(query)
            print("✓ 创建产品-类别关系")

    def create_product_brand_relations(self):
        """创建产品-品牌关系"""
        query = """
        MATCH (p:Product), (b:Brand)
        WHERE p.name CONTAINS b.name
        CREATE (p)-[:PRODUCED_BY]->(b)
        WITH b
        MATCH (p:Product)-[:PRODUCED_BY]->(b)
        WITH b, count(p) AS cnt
        SET b.product_count = cnt
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("✓ 创建产品-品牌关系")

    def create_product_price_range_relations(self):
        """创建产品-价格区间关系"""
        query = """
        MATCH (p:Product), (pr:PriceRange)
        WHERE p.price >= pr.min_price AND p.price < pr.max_price
        CREATE (p)-[:IN_PRICE_RANGE]->(pr)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("✓ 创建产品-价格区间关系")

    def create_product_rating_relations(self):
        """创建产品-评分等级关系"""
        query = """
        MATCH (p:Product), (rl:RatingLevel)
        WHERE p.rating >= rl.min_rating AND p.rating < rl.max_rating
        CREATE (p)-[:HAS_RATING_LEVEL]->(rl)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("✓ 创建产品-评分等级关系")

    def create_product_storage_relations(self):
        """创建产品-存储容量关系"""
        query = """
        MATCH (p:Product), (s:Storage)
        WHERE p.storage = s.capacity
        CREATE (p)-[:HAS_STORAGE]->(s)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("✓ 创建产品-存储容量关系")

    def create_similar_product_relations(self):
        """创建相似产品关系"""
        query = """
        MATCH (p1:Product)-[:BELONGS_TO_CATEGORY]->(c:Category)<-[:BELONGS_TO_CATEGORY]-(p2:Product)
        WHERE p1.product_id < p2.product_id
          AND abs(p1.price - p2.price) < $price_threshold
          AND abs(p1.rating - p2.rating) < $rating_threshold
        WITH p1, p2,
             1.0 - (abs(p1.price - p2.price) / $price_threshold) * 0.6
             - (abs(p1.rating - p2.rating) / $rating_threshold) * 0.4 AS similarity
        WHERE similarity > 0.6
        CREATE (p1)-[:SIMILAR_TO {similarity_score: similarity}]->(p2)
        CREATE (p2)-[:SIMILAR_TO {similarity_score: similarity}]->(p1)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(
                query,
                price_threshold=GraphConfig.SIMILARITY_PRICE_THRESHOLD,
                rating_threshold=GraphConfig.SIMILARITY_RATING_THRESHOLD
            )
            print("✓ 创建相似产品关系")

    def create_compete_relations(self):
        """创建竞品关系"""
        query = """
        MATCH (p1:Product)-[:BELONGS_TO_CATEGORY]->(c:Category)<-[:BELONGS_TO_CATEGORY]-(p2:Product)
        MATCH (p1)-[:IN_PRICE_RANGE]->(pr:PriceRange)<-[:IN_PRICE_RANGE]-(p2)
        WHERE p1.product_id < p2.product_id
        CREATE (p1)-[:COMPETES_WITH]->(p2)
        CREATE (p2)-[:COMPETES_WITH]->(p1)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("✓ 创建竞品关系")

    def create_brand_category_relations(self):
        """创建品牌-类别关系"""
        query = """
        MATCH (b:Brand)<-[:PRODUCED_BY]-(p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category)
        WITH b, c, count(p) AS product_count
        CREATE (b)-[:HAS_CATEGORY {product_count: product_count}]->(c)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("✓ 创建品牌-类别关系")

    def build_graph(self, df: pd.DataFrame):
        """构建完整知识图谱"""
        print("\n========== 开始构建知识图谱 ==========\n")

        # 1. 清空数据库
        self.clear_database()

        # 2. 创建约束
        self.create_constraints()

        # 3. 创建节点
        print("\n[创建节点]")
        self.create_products(df)
        self.create_categories(df)
        self.create_brands(df)
        self.create_price_ranges()
        self.create_rating_levels()
        self.create_storage_nodes(df)

        # 4. 创建关系
        print("\n[创建关系]")
        self.create_product_category_relations()
        self.create_product_brand_relations()
        self.create_product_price_range_relations()
        self.create_product_rating_relations()
        self.create_product_storage_relations()
        self.create_similar_product_relations()
        self.create_compete_relations()
        self.create_brand_category_relations()

        print("\n========== 知识图谱构建完成 ==========\n")

    def get_graph_statistics(self) -> Dict:
        """获取图谱统计信息"""
        stats = {}

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            # 节点统计
            result = session.run("""
                MATCH (n)
                RETURN labels(n)[0] AS label, count(n) AS count
                ORDER BY count DESC
            """)
            stats['nodes'] = {record['label']: record['count'] for record in result}

            # 关系统计
            result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) AS type, count(r) AS count
                ORDER BY count DESC
            """)
            stats['relationships'] = {record['type']: record['count'] for record in result}

            # 总计
            result = session.run("MATCH (n) RETURN count(n) AS total_nodes")
            stats['total_nodes'] = result.single()['total_nodes']

            result = session.run("MATCH ()-[r]->() RETURN count(r) AS total_relationships")
            stats['total_relationships'] = result.single()['total_relationships']

        return stats
```

### 5.4 图谱查询器 (graph_query.py)

```python
"""
知识图谱查询模块
"""
from neo4j import GraphDatabase
from typing import List, Dict, Any
from config import Neo4jConfig

class GraphQuery:
    """知识图谱查询类"""

    def __init__(self):
        self.driver = GraphDatabase.driver(
            Neo4jConfig.URI,
            auth=(Neo4jConfig.USER, Neo4jConfig.PASSWORD)
        )

    def close(self):
        """关闭连接"""
        self.driver.close()

    def _run_query(self, query: str, **params) -> List[Dict]:
        """执行查询"""
        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            result = session.run(query, **params)
            return [dict(record) for record in result]

    def get_product_by_id(self, product_id: int) -> Dict:
        """根据ID查询产品"""
        query = """
        MATCH (p:Product {product_id: $product_id})
        RETURN p
        """
        result = self._run_query(query, product_id=product_id)
        return result[0]['p'] if result else None

    def get_products_by_category(self, category: str, limit: int = 10) -> List[Dict]:
        """查询指定类别的产品"""
        query = """
        MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category {name: $category})
        RETURN p
        ORDER BY p.rating DESC, p.sales_count DESC
        LIMIT $limit
        """
        return self._run_query(query, category=category, limit=limit)

    def get_products_by_price_range(self, min_price: int, max_price: int) -> List[Dict]:
        """查询价格区间内的产品"""
        query = """
        MATCH (p:Product)
        WHERE p.price >= $min_price AND p.price <= $max_price
        RETURN p
        ORDER BY p.rating DESC
        """
        return self._run_query(query, min_price=min_price, max_price=max_price)

    def get_similar_products(self, product_id: int, limit: int = 5) -> List[Dict]:
        """查询相似产品"""
        query = """
        MATCH (p:Product {product_id: $product_id})-[s:SIMILAR_TO]->(similar:Product)
        RETURN similar, s.similarity_score AS score
        ORDER BY score DESC
        LIMIT $limit
        """
        return self._run_query(query, product_id=product_id, limit=limit)

    def get_competing_products(self, product_id: int) -> List[Dict]:
        """查询竞品"""
        query = """
        MATCH (p:Product {product_id: $product_id})-[:COMPETES_WITH]->(competitor:Product)
        RETURN competitor
        ORDER BY competitor.rating DESC, competitor.sales_count DESC
        """
        return self._run_query(query, product_id=product_id)

    def get_top_rated_products(self, category: str = None, limit: int = 10) -> List[Dict]:
        """查询高评分产品"""
        if category:
            query = """
            MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category {name: $category})
            RETURN p
            ORDER BY p.rating DESC, p.sales_count DESC
            LIMIT $limit
            """
            return self._run_query(query, category=category, limit=limit)
        else:
            query = """
            MATCH (p:Product)
            RETURN p
            ORDER BY p.rating DESC, p.sales_count DESC
            LIMIT $limit
            """
            return self._run_query(query, limit=limit)

    def get_hot_products(self, category: str = None, limit: int = 10) -> List[Dict]:
        """查询热销产品"""
        if category:
            query = """
            MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category {name: $category})
            RETURN p
            ORDER BY p.sales_count DESC, p.rating DESC
            LIMIT $limit
            """
            return self._run_query(query, category=category, limit=limit)
        else:
            query = """
            MATCH (p:Product)
            RETURN p
            ORDER BY p.sales_count DESC, p.rating DESC
            LIMIT $limit
            """
            return self._run_query(query, limit=limit)

    def get_category_statistics(self) -> List[Dict]:
        """查询类别统计"""
        query = """
        MATCH (c:Category)<-[:BELONGS_TO_CATEGORY]-(p:Product)
        WITH c,
             count(p) AS product_count,
             avg(p.price) AS avg_price,
             avg(p.rating) AS avg_rating,
             sum(p.sales_count) AS total_sales
        RETURN c.name AS category,
               product_count,
               round(avg_price) AS avg_price,
               round(avg_rating * 10) / 10 AS avg_rating,
               total_sales
        ORDER BY product_count DESC
        """
        return self._run_query(query)

    def get_price_range_distribution(self) -> List[Dict]:
        """查询价格区间分布"""
        query = """
        MATCH (pr:PriceRange)<-[:IN_PRICE_RANGE]-(p:Product)
        WITH pr, count(p) AS product_count
        RETURN pr.range_name AS price_range,
               pr.min_price AS min_price,
               pr.max_price AS max_price,
               product_count
        ORDER BY min_price
        """
        return self._run_query(query)

    def recommend_products(self, product_id: int, limit: int = 5) -> List[Dict]:
        """产品推荐（基于相似度和竞品）"""
        query = """
        MATCH (p:Product {product_id: $product_id})
        MATCH (p)-[:SIMILAR_TO]->(similar:Product)
        WITH similar, 'similar' AS reason
        RETURN similar, reason
        UNION
        MATCH (p:Product {product_id: $product_id})
        MATCH (p)-[:COMPETES_WITH]->(competitor:Product)
        WHERE competitor.rating >= p.rating
        WITH competitor AS similar, 'better_competitor' AS reason
        RETURN similar, reason
        LIMIT $limit
        """
        return self._run_query(query, product_id=product_id, limit=limit)

    def search_products(self, keyword: str, limit: int = 20) -> List[Dict]:
        """关键词搜索产品"""
        query = """
        MATCH (p:Product)
        WHERE p.name CONTAINS $keyword OR p.model CONTAINS $keyword
        RETURN p
        ORDER BY p.rating DESC, p.sales_count DESC
        LIMIT $limit
        """
        return self._run_query(query, keyword=keyword, limit=limit)

    def get_product_path(self, product_id: int, depth: int = 2) -> List[Dict]:
        """查询产品的关系路径"""
        query = """
        MATCH path = (p:Product {product_id: $product_id})-[*1..$depth]-(related)
        RETURN path
        LIMIT 50
        """
        return self._run_query(query, product_id=product_id, depth=depth)
```

---

## 六、构建脚本

### 6.1 主构建脚本 (scripts/build_graph.py)

```python
"""
知识图谱构建主脚本
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_processor import DataProcessor
from graph_builder import GraphBuilder
import json

def main():
    """主函数"""
    print("=" * 60)
    print("华为产品知识图谱构建系统")
    print("=" * 60)

    # 1. 数据处理
    print("\n[步骤 1] 数据处理")
    print("-" * 60)
    processor = DataProcessor("../../data.xlsx")
    df = processor.process()

    # 显示统计信息
    stats = processor.get_statistics()
    print(f"\n数据统计:")
    print(f"  总产品数: {stats['total_products']}")
    print(f"  类别数: {stats['categories']}")
    print(f"  品牌数: {stats['brands']}")
    print(f"  价格范围: {stats['price_range']['min']} - {stats['price_range']['max']} 元")
    print(f"  平均价格: {stats['price_range']['avg']:.2f} 元")
    print(f"  评分范围: {stats['rating_range']['min']} - {stats['rating_range']['max']}")
    print(f"  平均评分: {stats['rating_range']['avg']:.2f}")

    # 2. 构建图谱
    print("\n[步骤 2] 构建知识图谱")
    print("-" * 60)
    builder = GraphBuilder()
    builder.build_graph(df)

    # 3. 图谱统计
    print("\n[步骤 3] 图谱统计")
    print("-" * 60)
    graph_stats = builder.get_graph_statistics()

    print(f"\n节点统计:")
    for label, count in graph_stats['nodes'].items():
        print(f"  {label}: {count}")

    print(f"\n关系统计:")
    for rel_type, count in graph_stats['relationships'].items():
        print(f"  {rel_type}: {count}")

    print(f"\n总计:")
    print(f"  总节点数: {graph_stats['total_nodes']}")
    print(f"  总关系数: {graph_stats['total_relationships']}")

    # 保存统计信息
    output_dir = "../output"
    os.makedirs(output_dir, exist_ok=True)

    with open(f"{output_dir}/graph_statistics.json", 'w', encoding='utf-8') as f:
        json.dump(graph_stats, f, ensure_ascii=False, indent=2)

    print(f"\n✓ 统计信息已保存到: {output_dir}/graph_statistics.json")

    # 关闭连接
    builder.close()

    print("\n" + "=" * 60)
    print("知识图谱构建完成！")
    print("=" * 60)
    print("\n访问 Neo4j Browser: http://localhost:7474")
    print("用户名: neo4j")
    print("密码: password123")

if __name__ == "__main__":
    main()
```

### 6.2 查询示例脚本 (scripts/query_examples.py)

```python
"""
知识图谱查询示例
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from graph_query import GraphQuery
import json

def print_products(products, title):
    """打印产品列表"""
    print(f"\n{title}")
    print("-" * 80)
    for i, item in enumerate(products, 1):
        p = item.get('p') or item.get('similar') or item.get('competitor')
        if p:
            print(f"{i}. {p['name']} - ¥{p['price']} - 评分:{p['rating']} - 销量:{p['sales_count']}")
            if 'score' in item:
                print(f"   相似度: {item['score']:.2f}")

def main():
    """主函数"""
    query = GraphQuery()

    print("=" * 80)
    print("知识图谱查询示例")
    print("=" * 80)

    # 1. 查询某个类别的产品
    print("\n[示例 1] 查询手机类别的Top 10产品")
    products = query.get_products_by_category("手机", limit=10)
    print_products(products, "手机类Top 10（按评分和销量排序）")

    # 2. 查询价格区间产品
    print("\n[示例 2] 查询5000-8000元价格区间的产品")
    products = query.get_products_by_price_range(5000, 8000)
    print_products(products[:10], "5000-8000元价格区间产品")

    # 3. 查询相似产品
    print("\n[示例 3] 查询相似产品（以product_id=1为例）")
    similar = query.get_similar_products(1, limit=5)
    print_products(similar, "相似产品推荐")

    # 4. 查询竞品
    print("\n[示例 4] 查询竞品（以product_id=1为例）")
    competitors = query.get_competing_products(1)
    print_products(competitors[:5], "竞品列表")

    # 5. 查询高评分产品
    print("\n[示例 5] 全站高评分Top 10产品")
    top_rated = query.get_top_rated_products(limit=10)
    print_products(top_rated, "高评分Top 10")

    # 6. 查询热销产品
    print("\n[示例 6] 全站热销Top 10产品")
    hot_products = query.get_hot_products(limit=10)
    print_products(hot_products, "热销Top 10")

    # 7. 类别统计
    print("\n[示例 7] 类别统计信息")
    print("-" * 80)
    category_stats = query.get_category_statistics()
    for stat in category_stats:
        print(f"{stat['category']}: {stat['product_count']}个产品, "
              f"平均价格¥{stat['avg_price']}, "
              f"平均评分{stat['avg_rating']}, "
              f"总销量{stat['total_sales']}")

    # 8. 价格区间分布
    print("\n[示例 8] 价格区间分布")
    print("-" * 80)
    price_dist = query.get_price_range_distribution()
    for dist in price_dist:
        print(f"{dist['price_range']} (¥{dist['min_price']}-¥{dist['max_price']}): "
              f"{dist['product_count']}个产品")

    # 9. 关键词搜索
    print("\n[示例 9] 关键词搜索: 'Mate'")
    search_results = query.search_products("Mate", limit=10)
    print_products(search_results, "搜索结果")

    # 10. 产品推荐
    print("\n[示例 10] 产品推荐（以product_id=1为例）")
    recommendations = query.recommend_products(1, limit=5)
    print_products(recommendations, "推荐产品")

    query.close()

    print("\n" + "=" * 80)
    print("查询示例完成")
    print("=" * 80)

if __name__ == "__main__":
    main()
```

---

## 七、可视化方案

### 7.1 Pyvis可视化 (graph_visualizer.py)

```python
"""
知识图谱可视化模块
"""
from pyvis.network import Network
from neo4j import GraphDatabase
from config import Neo4jConfig
import os

class GraphVisualizer:
    """图谱可视化类"""

    def __init__(self):
        self.driver = GraphDatabase.driver(
            Neo4jConfig.URI,
            auth=(Neo4jConfig.USER, Neo4jConfig.PASSWORD)
        )

    def close(self):
        """关闭连接"""
        self.driver.close()

    def visualize_product_network(self, product_id: int, depth: int = 2, output_file: str = "product_network.html"):
        """可视化产品关系网络"""
        net = Network(height="800px", width="100%", bgcolor="#222222", font_color="white")
        net.barnes_hut()

        query = """
        MATCH path = (p:Product {product_id: $product_id})-[*1..$depth]-(related)
        RETURN path
        LIMIT 100
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            result = session.run(query, product_id=product_id, depth=depth)

            for record in result:
                path = record['path']
                for node in path.nodes:
                    labels = list(node.labels)
                    label = labels[0] if labels else "Unknown"

                    # 设置节点颜色
                    color_map = {
                        "Product": "#FF6B6B",
                        "Category": "#4ECDC4",
                        "Brand": "#45B7D1",
                        "PriceRange": "#FFA07A",
                        "RatingLevel": "#98D8C8",
                        "Storage": "#FFD93D"
                    }
                    color = color_map.get(label, "#CCCCCC")

                    # 节点标题
                    title = f"{label}: {dict(node).get('name', dict(node).get('range_name', str(node.id)))}"

                    net.add_node(
                        node.id,
                        label=dict(node).get('name', str(node.id))[:20],
                        title=title,
                        color=color,
                        size=20 if label == "Product" else 15
                    )

                for rel in path.relationships:
                    net.add_edge(
                        rel.start_node.id,
                        rel.end_node.id,
                        title=rel.type
                    )

        net.show(output_file)
        print(f"✓ 可视化已保存到: {output_file}")

    def visualize_category_overview(self, output_file: str = "category_overview.html"):
        """可视化类别概览"""
        net = Network(height="800px", width="100%", bgcolor="#222222", font_color="white")

        query = """
        MATCH (c:Category)
        OPTIONAL MATCH (c)<-[:BELONGS_TO_CATEGORY]-(p:Product)
        WITH c, count(p) AS product_count
        RETURN c, product_count
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            result = session.run(query)

            for record in result:
                category = record['c']
                count = record['product_count']

                net.add_node(
                    category.id,
                    label=category['name'],
                    title=f"{category['name']}: {count}个产品",
                    color="#4ECDC4",
                    size=20 + count / 10
                )

        net.show(output_file)
        print(f"✓ 类别概览已保存到: {output_file}")
```

---

## 八、API接口 (api/app.py)

```python
"""
Flask REST API
"""
from flask import Flask, jsonify, request
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from graph_query import GraphQuery

app = Flask(__name__)
query_service = GraphQuery()

@app.route('/api/products/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """获取产品详情"""
    product = query_service.get_product_by_id(product_id)
    return jsonify(product) if product else jsonify({"error": "Product not found"}), 404

@app.route('/api/products/category/<category>', methods=['GET'])
def get_products_by_category(category):
    """按类别查询产品"""
    limit = request.args.get('limit', 10, type=int)
    products = query_service.get_products_by_category(category, limit)
    return jsonify(products)

@app.route('/api/products/search', methods=['GET'])
def search_products():
    """搜索产品"""
    keyword = request.args.get('keyword', '')
    limit = request.args.get('limit', 20, type=int)
    products = query_service.search_products(keyword, limit)
    return jsonify(products)

@app.route('/api/products/<int:product_id>/similar', methods=['GET'])
def get_similar_products(product_id):
    """获取相似产品"""
    limit = request.args.get('limit', 5, type=int)
    similar = query_service.get_similar_products(product_id, limit)
    return jsonify(similar)

@app.route('/api/products/<int:product_id>/recommend', methods=['GET'])
def recommend_products(product_id):
    """产品推荐"""
    limit = request.args.get('limit', 5, type=int)
    recommendations = query_service.recommend_products(product_id, limit)
    return jsonify(recommendations)

@app.route('/api/statistics/categories', methods=['GET'])
def get_category_statistics():
    """类别统计"""
    stats = query_service.get_category_statistics()
    return jsonify(stats)

@app.route('/api/statistics/price-ranges', methods=['GET'])
def get_price_range_distribution():
    """价格分布"""
    distribution = query_service.get_price_range_distribution()
    return jsonify(distribution)

@app.route('/api/products/top-rated', methods=['GET'])
def get_top_rated():
    """高评分产品"""
    category = request.args.get('category', None)
    limit = request.args.get('limit', 10, type=int)
    products = query_service.get_top_rated_products(category, limit)
    return jsonify(products)

@app.route('/api/products/hot', methods=['GET'])
def get_hot_products():
    """热销产品"""
    category = request.args.get('category', None)
    limit = request.args.get('limit', 10, type=int)
    products = query_service.get_hot_products(category, limit)
    return jsonify(products)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
```

---

## 九、部署指南

### 9.1 本地部署

```bash
# 1. 启动Neo4j（Docker方式）
已经启动

# 2. 安装Python依赖
cd graph
pip install -r requirements.txt

# 3. 构建知识图谱
cd scripts
python build_graph.py

# 4. 运行查询示例
python query_examples.py

# 5. 启动API服务
cd ../api
python app.py
```

## 十、Cypher查询示例

### 10.1 基础查询

```cypher
-- 查询所有手机
MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category {name: '手机'})
RETURN p
LIMIT 10;

-- 查询某个产品的所有关系
MATCH (p:Product {product_id: 1})-[r]-(related)
RETURN p, r, related;

-- 查询某类别的平均价格和评分
MATCH (p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category)
RETURN c.name AS category,
       count(p) AS product_count,
       avg(p.price) AS avg_price,
       avg(p.rating) AS avg_rating
ORDER BY product_count DESC;
```

### 10.2 高级查询

```cypher
-- 查询高性价比产品（评分>4.5且价格<5000）
MATCH (p:Product)
WHERE p.rating > 4.5 AND p.price < 5000
RETURN p
ORDER BY p.rating DESC, p.price ASC
LIMIT 20;

-- 查询相似产品（同类别、价格相近）
MATCH (p:Product {product_id: 1})-[:BELONGS_TO_CATEGORY]->(c:Category)
MATCH (similar:Product)-[:BELONGS_TO_CATEGORY]->(c)
WHERE abs(p.price - similar.price) < 1000
  AND p.product_id <> similar.product_id
RETURN similar
ORDER BY abs(p.price - similar.price), abs(p.rating - similar.rating)
LIMIT 10;

-- 查询某价格区间的畅销产品
MATCH (p:Product)-[:IN_PRICE_RANGE]->(pr:PriceRange {range_name: '中高端'})
RETURN p
ORDER BY p.sales_count DESC
LIMIT 10;
```

### 10.3 推荐查询

```cypher
-- 基于相似度的推荐
MATCH (p:Product {product_id: 1})-[s:SIMILAR_TO]->(similar:Product)
RETURN similar, s.similarity_score AS score
ORDER BY score DESC
LIMIT 5;

-- 同类竞品推荐
MATCH (p:Product {product_id: 1})-[:COMPETES_WITH]->(competitor:Product)
WHERE competitor.rating >= p.rating
RETURN competitor
ORDER BY competitor.rating DESC, competitor.sales_count DESC
LIMIT 5;

-- 价格升级推荐
MATCH (p:Product {product_id: 1})-[:BELONGS_TO_CATEGORY]->(c:Category)
MATCH (upgrade:Product)-[:BELONGS_TO_CATEGORY]->(c)
WHERE upgrade.price > p.price AND upgrade.price < p.price * 1.5
RETURN upgrade
ORDER BY upgrade.rating DESC
LIMIT 5;
```

---

## 十一、性能优化

### 11.1 索引优化

```cypher
-- 创建索引
CREATE INDEX product_name IF NOT EXISTS FOR (p:Product) ON (p.name);
CREATE INDEX product_price IF NOT EXISTS FOR (p:Product) ON (p.price);
CREATE INDEX product_rating IF NOT EXISTS FOR (p:Product) ON (p.rating);
CREATE INDEX product_sales IF NOT EXISTS FOR (p:Product) ON (p.sales_count);

-- 创建复合索引
CREATE INDEX product_price_rating IF NOT EXISTS
FOR (p:Product) ON (p.price, p.rating);
```

### 11.2 查询优化

- 使用PROFILE分析查询性能
- 限制返回结果数量（LIMIT）
- 使用参数化查询
- 合理使用索引和约束
- 避免全图扫描

### 11.3 内存配置

```conf
# neo4j.conf
dbms.memory.heap.initial_size=2G
dbms.memory.heap.max_size=4G
dbms.memory.pagecache.size=2G
```

---

## 十二、扩展方向

### 12.1 功能扩展

1. **用户行为图谱**: 加入用户浏览、购买、收藏等行为
2. **时间序列分析**: 分析产品价格、销量的时间变化趋势
3. **库存预警**: 基于销量和库存的智能补货建议
4. **情感分析**: 集成评论数据进行情感分析
5. **图算法应用**:
   - PageRank: 产品重要性排名
   - 社区发现: 产品聚类
   - 最短路径: 产品关联路径分析

### 12.2 技术扩展

1. **图神经网络(GNN)**: 深度学习推荐
2. **知识推理**: SPARQL查询支持
3. **实时更新**: Kafka + Neo4j实时数据流
4. **多语言支持**: 国际化
5. **移动端应用**: React Native/Flutter

---

## 十三、总结

本方案提供了基于Neo4j的完整知识图谱构建解决方案，包括：

- 完整的数据模型设计
- 模块化的代码实现
- 丰富的查询接口
- 可视化展示
- REST API服务
- 部署和优化指南

**技术优势：**
- 高性能图查询
- 灵活的关系建模
- 强大的Cypher查询语言
- 可扩展的架构设计

**适用场景：**
- 产品推荐系统
- 智能搜索
- 关联分析
- 数据挖掘
- 决策支持

---

## 附录

### A. 依赖清单 (requirements.txt)

```txt
neo4j==5.14.0
pandas==2.1.0
openpyxl==3.1.2
pyvis==0.3.2
flask==3.0.0
networkx==3.2
```

### B. 参考资料

- Neo4j官方文档: https://neo4j.com/docs/
- Cypher查询语言: https://neo4j.com/developer/cypher/
- Python Driver: https://neo4j.com/docs/python-manual/current/
- Graph Data Science: https://neo4j.com/docs/graph-data-science/

---

**文档版本**: 1.0
**创建日期**: 2026-01-13
**作者**: Claude Code
**最后更新**: 2026-01-13
