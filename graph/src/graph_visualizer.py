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

            added_nodes = set()
            added_edges = set()

            for record in result:
                path = record['path']

                # 添加节点
                for node in path.nodes:
                    if node.id not in added_nodes:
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

                        # 获取节点属性
                        node_dict = dict(node)

                        # 节点标题
                        title = f"{label}: {node_dict.get('name', node_dict.get('range_name', node_dict.get('level', str(node.id))))}"

                        net.add_node(
                            node.id,
                            label=str(node_dict.get('name', node_dict.get('range_name', node_dict.get('level', node.id))))[:20],
                            title=title,
                            color=color,
                            size=25 if label == "Product" else 15
                        )
                        added_nodes.add(node.id)

                # 添加边
                for rel in path.relationships:
                    edge_id = (rel.start_node.id, rel.end_node.id, rel.type)
                    if edge_id not in added_edges:
                        net.add_edge(
                            rel.start_node.id,
                            rel.end_node.id,
                            title=rel.type
                        )
                        added_edges.add(edge_id)

        net.show(output_file)
        print(f"[OK] 可视化已保存到: {output_file}")

    def visualize_category_overview(self, output_file: str = "category_overview.html"):
        """可视化类别概览"""
        net = Network(height="800px", width="100%", bgcolor="#222222", font_color="white")
        net.barnes_hut()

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
        print(f"[OK] 类别概览已保存到: {output_file}")
