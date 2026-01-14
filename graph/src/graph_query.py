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
