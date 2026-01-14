"""
测试Neo4j连接
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from neo4j import GraphDatabase
from config import Neo4jConfig

def test_connection():
    """测试数据库连接"""
    print("=" * 60)
    print("测试Neo4j连接")
    print("=" * 60)
    print(f"\n连接信息:")
    print(f"  URI: {Neo4jConfig.URI}")
    print(f"  Database: {Neo4jConfig.DATABASE}")
    print(f"  User: {Neo4jConfig.USER}")

    try:
        print("\n正在连接...")
        driver = GraphDatabase.driver(
            Neo4jConfig.URI,
            auth=(Neo4jConfig.USER, Neo4jConfig.PASSWORD)
        )

        with driver.session(database=Neo4jConfig.DATABASE) as session:
            result = session.run("RETURN 1 AS test")
            record = result.single()
            if record and record['test'] == 1:
                print("✓ 连接成功！")

                # 查询数据库信息
                result = session.run("CALL dbms.components() YIELD name, versions, edition")
                for record in result:
                    print(f"\nNeo4j版本信息:")
                    print(f"  名称: {record['name']}")
                    print(f"  版本: {record['versions'][0]}")
                    print(f"  版本: {record['edition']}")

                # 查询节点数量
                result = session.run("MATCH (n) RETURN count(n) AS count")
                count = result.single()['count']
                print(f"\n当前数据库节点数: {count}")

        driver.close()
        print("\n" + "=" * 60)
        print("连接测试完成")
        print("=" * 60)

    except Exception as e:
        print(f"\n✗ 连接失败: {e}")
        print("\n请检查:")
        print("  1. Neo4j服务是否运行")
        print("  2. 连接信息是否正确 (IP、端口、用户名、密码)")
        print("  3. 数据库是否存在")
        print("  4. 网络是否可达")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_connection()
