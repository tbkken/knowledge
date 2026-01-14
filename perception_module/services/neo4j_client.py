"""
Neo4j客户端 - 用于知识图谱查询
适配已有的华为产品知识图谱结构
"""
import logging
from typing import Optional, List, Dict, Any
from neo4j import GraphDatabase, Driver

logger = logging.getLogger(__name__)


class EntityCandidate:
    """实体候选项"""

    def __init__(self, entity_id: str, name: str, aliases: List[str], confidence: float, metadata: Dict[str, Any]):
        self.entity_id = entity_id
        self.name = name
        self.aliases = aliases
        self.confidence = confidence
        self.metadata = metadata

    def to_dict(self) -> dict:
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "aliases": self.aliases,
            "confidence": self.confidence,
            "metadata": self.metadata
        }


class Neo4jClient:
    """Neo4j客户端封装"""

    def __init__(
        self,
        uri: str = "bolt://192.168.33.10:7687",
        user: str = "neo4j",
        password: str = "12345678",
        database: str = "neo4j"
    ):
        """
        初始化Neo4j客户端

        Args:
            uri: Neo4j连接URI
            user: 用户名
            password: 密码
            database: 数据库名
        """
        self.driver: Driver = GraphDatabase.driver(uri, auth=(user, password))
        self.database = database
        logger.info(f"Neo4j client initialized: {uri}/{database}")

    def close(self):
        """关闭连接"""
        self.driver.close()
        logger.info("Neo4j client closed")

    def search_entity(
        self,
        query: str,
        entity_type: Optional[str] = None,
        limit: int = 5
    ) -> List[EntityCandidate]:
        """
        搜索实体（适配华为产品知识图谱）

        Args:
            query: 查询字符串
            entity_type: 实体类型（如：mobile_phone, brand等）
            limit: 返回结果数量限制

        Returns:
            实体候选列表
        """
        try:
            # 处理空查询
            if not query:
                logger.warning("Empty query string provided")
                return []

            with self.driver.session(database=self.database) as session:
                # 构建查询参数
                params = {"query": query.lower(), "limit": limit}

                # 根据实体类型选择查询策略
                if entity_type == "product" or entity_type == "mobile_phone":
                    # 查询产品节点
                    cypher = """
                        MATCH (p:Product)
                        OPTIONAL MATCH (p)-[:BELONGS_TO_CATEGORY]->(c:Category)
                        OPTIONAL MATCH (p)-[:PRODUCED_BY]->(b:Brand)
                        WHERE
                            toLower(p.name) = $query
                            OR toLower(p.name) CONTAINS $query
                            OR toLower(p.model) CONTAINS $query
                        RETURN
                            toString(p.product_id) AS entity_id,
                            p.name AS name,
                            p.model AS model,
                            p.price AS price,
                            p.rating AS rating,
                            p.sales_count AS sales_count,
                            p.storage AS storage,
                            c.name AS category,
                            b.name AS brand,
                            CASE
                                WHEN toLower(p.name) = $query THEN 1
                                WHEN toLower(p.model) = $query THEN 2
                                ELSE 3
                            END AS match_priority
                        ORDER BY match_priority, p.sales_count DESC, p.rating DESC
                        LIMIT $limit
                    """
                elif entity_type == "brand":
                    # 查询品牌节点
                    cypher = """
                        MATCH (b:Brand)
                        WHERE toLower(b.name) = $query OR toLower(b.name) CONTAINS $query
                        OPTIONAL MATCH (b)-[:HAS_CATEGORY]->(c:Category)
                        RETURN
                            b.name AS entity_id,
                            b.name AS name,
                            'brand' AS entity_type,
                            b.product_count AS popularity,
                            collect(c.name) AS categories
                        ORDER BY b.product_count DESC
                        LIMIT $limit
                    """
                elif entity_type == "category":
                    # 查询类别节点
                    cypher = """
                        MATCH (c:Category)
                        WHERE toLower(c.name) = $query OR toLower(c.name) CONTAINS $query
                        RETURN
                            c.name AS entity_id,
                            c.name AS name,
                            'category' AS entity_type,
                            c.product_count AS popularity
                        ORDER BY c.product_count DESC
                        LIMIT $limit
                    """
                else:
                    # 通用查询：搜索产品
                    cypher = """
                        MATCH (p:Product)
                        OPTIONAL MATCH (p)-[:BELONGS_TO_CATEGORY]->(c:Category)
                        OPTIONAL MATCH (p)-[:PRODUCED_BY]->(b:Brand)
                        WHERE
                            toLower(p.name) CONTAINS $query
                            OR toLower(p.model) CONTAINS $query
                        RETURN
                            toString(p.product_id) AS entity_id,
                            p.name AS name,
                            p.model AS model,
                            p.price AS price,
                            p.rating AS rating,
                            p.sales_count AS sales_count,
                            p.storage AS storage,
                            c.name AS category,
                            b.name AS brand,
                            CASE
                                WHEN toLower(p.name) = $query THEN 1
                                WHEN toLower(p.model) = $query THEN 2
                                WHEN toLower(p.name) CONTAINS $query THEN 3
                                ELSE 4
                            END AS match_priority
                        ORDER BY match_priority, p.sales_count DESC, p.rating DESC
                        LIMIT $limit
                    """

                result = session.run(cypher, params)
                records = list(result)

                candidates = []
                for record in records:
                    # 提取基本信息
                    name = record.get("name", "")
                    entity_id = record.get("entity_id", "")

                    # 计算置信度
                    query_lower = query.lower()
                    name_lower = name.lower()
                    model = record.get("model", "")
                    model_lower = model.lower() if model else ""

                    # 根据匹配程度计算置信度
                    if name_lower == query_lower or model_lower == query_lower:
                        confidence = 0.95
                    elif query_lower in name_lower or query_lower in model_lower:
                        confidence = 0.85
                    else:
                        confidence = 0.75

                    # 生成别名（从产品名称和型号）
                    aliases = []
                    if model and model != name:
                        aliases.append(model)

                    # 提取品牌和型号作为别名
                    brand = record.get("brand", "")
                    if brand and brand in name:
                        # 提取不含品牌的部分作为别名
                        model_only = name.replace(brand, "").strip()
                        if model_only and model_only not in aliases:
                            aliases.append(model_only)

                    # 构建元数据（确保字符串字段不为None）
                    metadata = {
                        "type": entity_type or record.get("category") or "product",
                        "brand": record.get("brand") or "",
                        "model": record.get("model") or "",
                        "popularity": record.get("sales_count", record.get("popularity", 0)),
                        "price": record.get("price") or 0,
                        "rating": record.get("rating") or 0,
                        "storage": record.get("storage") or "",
                        "category": record.get("category") or ""
                    }

                    candidate = EntityCandidate(
                        entity_id=entity_id,
                        name=name,
                        aliases=aliases,
                        confidence=confidence,
                        metadata=metadata
                    )
                    candidates.append(candidate)

                logger.info(f"Entity search: query='{query}', type={entity_type}, found={len(candidates)}")
                if candidates:
                    logger.info(f"Top result: {candidates[0].name} (confidence={candidates[0].confidence:.2f})")

                return candidates

        except Exception as e:
            logger.error(f"Failed to search entity: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []

    def get_entity_by_id(self, entity_id: str) -> Optional[EntityCandidate]:
        """
        根据ID获取实体（适配华为产品知识图谱）

        Args:
            entity_id: 实体ID（产品ID）

        Returns:
            实体候选项
        """
        try:
            with self.driver.session(database=self.database) as session:
                # 尝试作为产品ID查询
                cypher = """
                    MATCH (p:Product)
                    WHERE toString(p.product_id) = $entity_id
                    OPTIONAL MATCH (p)-[:BELONGS_TO_CATEGORY]->(c:Category)
                    OPTIONAL MATCH (p)-[:PRODUCED_BY]->(b:Brand)
                    RETURN
                        toString(p.product_id) AS entity_id,
                        p.name AS name,
                        p.model AS model,
                        p.price AS price,
                        p.rating AS rating,
                        p.sales_count AS sales_count,
                        p.storage AS storage,
                        c.name AS category,
                        b.name AS brand
                """

                result = session.run(cypher, {"entity_id": entity_id})
                record = result.single()

                if not record:
                    # 尝试作为品牌名称查询
                    cypher_brand = """
                        MATCH (b:Brand)
                        WHERE b.name = $entity_id
                        RETURN
                            b.name AS entity_id,
                            b.name AS name,
                            'brand' AS entity_type,
                            b.product_count AS popularity
                    """
                    result = session.run(cypher_brand, {"entity_id": entity_id})
                    record = result.single()

                if not record:
                    logger.warning(f"Entity not found by ID: {entity_id}")
                    return None

                # 生成别名
                name = record.get("name", "")
                model = record.get("model", "")
                aliases = []
                if model and model != name:
                    aliases.append(model)

                candidate = EntityCandidate(
                    entity_id=record["entity_id"],
                    name=name,
                    aliases=aliases,
                    confidence=1.0,
                    metadata={
                        "type": record.get("category") or record.get("entity_type") or "product",
                        "brand": record.get("brand") or "",
                        "model": record.get("model") or "",
                        "popularity": record.get("sales_count", record.get("popularity", 0)),
                        "price": record.get("price") or 0,
                        "rating": record.get("rating") or 0,
                        "storage": record.get("storage") or "",
                        "category": record.get("category") or ""
                    }
                )

                logger.debug(f"Entity found by ID: {entity_id} -> {name}")
                return candidate

        except Exception as e:
            logger.error(f"Failed to get entity by ID: {e}")
            return None

    def get_product_details(self, product_id: int) -> Optional[Dict[str, Any]]:
        """
        获取产品详细信息

        Args:
            product_id: 产品ID

        Returns:
            产品详细信息字典
        """
        try:
            with self.driver.session(database=self.database) as session:
                cypher = """
                    MATCH (p:Product {product_id: $product_id})
                    OPTIONAL MATCH (p)-[:BELONGS_TO_CATEGORY]->(c:Category)
                    OPTIONAL MATCH (p)-[:PRODUCED_BY]->(b:Brand)
                    OPTIONAL MATCH (p)-[:IN_PRICE_RANGE]->(pr:PriceRange)
                    OPTIONAL MATCH (p)-[:HAS_RATING_LEVEL]->(rl:RatingLevel)
                    OPTIONAL MATCH (p)-[:HAS_STORAGE]->(s:Storage)
                    RETURN
                        p.product_id AS product_id,
                        p.name AS name,
                        p.model AS model,
                        p.price AS price,
                        p.rating AS rating,
                        p.sales_count AS sales_count,
                        p.stock AS stock,
                        p.storage AS storage,
                        c.name AS category,
                        b.name AS brand,
                        pr.range_name AS price_range,
                        rl.level AS rating_level,
                        s.capacity AS storage_capacity
                """

                result = session.run(cypher, {"product_id": product_id})
                record = result.single()

                if not record:
                    return None

                return dict(record)

        except Exception as e:
            logger.error(f"Failed to get product details: {e}")
            return None

    def search_similar_products(self, product_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        """
        查询相似产品

        Args:
            product_id: 产品ID
            limit: 返回数量

        Returns:
            相似产品列表
        """
        try:
            with self.driver.session(database=self.database) as session:
                cypher = """
                    MATCH (p:Product {product_id: $product_id})-[s:SIMILAR_TO]->(similar:Product)
                    OPTIONAL MATCH (similar)-[:BELONGS_TO_CATEGORY]->(c:Category)
                    OPTIONAL MATCH (similar)-[:PRODUCED_BY]->(b:Brand)
                    RETURN
                        similar.product_id AS product_id,
                        similar.name AS name,
                        similar.price AS price,
                        similar.rating AS rating,
                        s.similarity_score AS similarity,
                        c.name AS category,
                        b.name AS brand
                    ORDER BY s.similarity_score DESC
                    LIMIT $limit
                """

                result = session.run(cypher, {"product_id": product_id, "limit": limit})
                return [dict(record) for record in result]

        except Exception as e:
            logger.error(f"Failed to search similar products: {e}")
            return []

    def test_connection(self) -> bool:
        """测试连接"""
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run("RETURN 1 AS num")
                record = result.single()
                success = record["num"] == 1

                if success:
                    # 统计知识图谱数据
                    stats_query = """
                        MATCH (p:Product)
                        WITH count(p) as product_count
                        MATCH (c:Category)
                        WITH product_count, count(c) as category_count
                        MATCH (b:Brand)
                        RETURN product_count, category_count, count(b) as brand_count
                    """
                    result = session.run(stats_query)
                    stats = result.single()
                    if stats:
                        logger.info(f"Knowledge Graph Stats: Products={stats['product_count']}, "
                                  f"Categories={stats['category_count']}, Brands={stats['brand_count']}")

                return success
        except Exception as e:
            logger.error(f"Neo4j connection test failed: {e}")
            return False
