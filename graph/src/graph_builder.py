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
            print("[OK] 数据库已清空")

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

        print("[OK] 约束和索引创建完成")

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
            created_at: product.created_at,
            updated_at: product.updated_at
        })
        """

        products = df.to_dict('records')

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, products=products)

        print(f"[OK] 创建产品节点: {len(products)} 个")

    def create_categories(self, df: pd.DataFrame):
        """创建类别节点"""
        categories = df['category'].unique().tolist()

        query = """
        UNWIND $categories AS cat_name
        CREATE (c:Category {name: cat_name, product_count: 0})
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, categories=categories)

        print(f"[OK] 创建类别节点: {len(categories)} 个")

    def create_brands(self, df: pd.DataFrame):
        """创建品牌节点"""
        brands = df['brand'].unique().tolist()

        query = """
        UNWIND $brands AS brand_name
        CREATE (b:Brand {name: brand_name, product_count: 0})
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, brands=brands)

        print(f"[OK] 创建品牌节点: {len(brands)} 个")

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

        print(f"[OK] 创建价格区间节点: {len(GraphConfig.PRICE_RANGES)} 个")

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

        print(f"[OK] 创建评分等级节点: {len(GraphConfig.RATING_LEVELS)} 个")

    def create_storage_nodes(self, df: pd.DataFrame):
        """创建存储容量节点"""
        storages = df['storage'].unique().tolist()

        query = """
        UNWIND $storages AS storage_name
        CREATE (s:Storage {capacity: storage_name})
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, storages=storages)

        print(f"[OK] 创建存储容量节点: {len(storages)} 个")

    def create_product_category_relations(self, df: pd.DataFrame):
        """创建产品-类别关系"""
        # 使用DataFrame直接建立关系映射
        query = """
        UNWIND $relations AS rel
        MATCH (p:Product {product_id: rel.product_id})
        MATCH (c:Category {name: rel.category})
        CREATE (p)-[:BELONGS_TO_CATEGORY]->(c)
        """

        relations = df[['product_id', 'category']].to_dict('records')

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, relations=relations)

        # 更新类别产品计数
        count_query = """
        MATCH (c:Category)<-[:BELONGS_TO_CATEGORY]-(p:Product)
        WITH c, count(p) AS cnt
        SET c.product_count = cnt
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(count_query)

        print("[OK] 创建产品-类别关系")

    def create_product_brand_relations(self, df: pd.DataFrame):
        """创建产品-品牌关系"""
        query = """
        UNWIND $relations AS rel
        MATCH (p:Product {product_id: rel.product_id})
        MATCH (b:Brand {name: rel.brand})
        CREATE (p)-[:PRODUCED_BY]->(b)
        """

        relations = df[['product_id', 'brand']].to_dict('records')

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query, relations=relations)

        # 更新品牌产品计数
        count_query = """
        MATCH (b:Brand)<-[:PRODUCED_BY]-(p:Product)
        WITH b, count(p) AS cnt
        SET b.product_count = cnt
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(count_query)

        print("[OK] 创建产品-品牌关系")

    def create_product_price_range_relations(self):
        """创建产品-价格区间关系"""
        query = """
        MATCH (p:Product), (pr:PriceRange)
        WHERE p.price >= pr.min_price AND p.price < pr.max_price
        CREATE (p)-[:IN_PRICE_RANGE]->(pr)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("[OK] 创建产品-价格区间关系")

    def create_product_rating_relations(self):
        """创建产品-评分等级关系"""
        query = """
        MATCH (p:Product), (rl:RatingLevel)
        WHERE p.rating >= rl.min_rating AND p.rating < rl.max_rating
        CREATE (p)-[:HAS_RATING_LEVEL]->(rl)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("[OK] 创建产品-评分等级关系")

    def create_product_storage_relations(self):
        """创建产品-存储容量关系"""
        query = """
        MATCH (p:Product), (s:Storage)
        WHERE p.storage = s.capacity
        CREATE (p)-[:HAS_STORAGE]->(s)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("[OK] 创建产品-存储容量关系")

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
            print("[OK] 创建相似产品关系")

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
            print("[OK] 创建竞品关系")

    def create_brand_category_relations(self):
        """创建品牌-类别关系"""
        query = """
        MATCH (b:Brand)<-[:PRODUCED_BY]-(p:Product)-[:BELONGS_TO_CATEGORY]->(c:Category)
        WITH b, c, count(p) AS product_count
        CREATE (b)-[:HAS_CATEGORY {product_count: product_count}]->(c)
        """

        with self.driver.session(database=Neo4jConfig.DATABASE) as session:
            session.run(query)
            print("[OK] 创建品牌-类别关系")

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
        self.create_product_category_relations(df)
        self.create_product_brand_relations(df)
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
