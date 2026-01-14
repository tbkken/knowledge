"""
创建Neo4j数据库
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from neo4j import GraphDatabase
from config import Neo4jConfig

def create_database():
    """创建数据库"""
    print("=" * 60)
    print("创建Neo4j数据库")
    print("=" * 60)
    print(f"\n连接信息:")
    print(f"  URI: {Neo4jConfig.URI}")
    print(f"  User: {Neo4jConfig.USER}")
    print(f"  目标数据库: {Neo4jConfig.DATABASE}")

    try:
        print("\n正在连接到系统数据库...")
        driver = GraphDatabase.driver(
            Neo4jConfig.URI,
            auth=(Neo4jConfig.USER, Neo4jConfig.PASSWORD)
        )

        # 连接到系统数据库
        with driver.session(database="system") as session:
            # 检查数据库是否存在
            print(f"\n检查数据库 '{Neo4jConfig.DATABASE}' 是否存在...")
            result = session.run("SHOW DATABASES")
            databases = [record["name"] for record in result]

            print(f"\n当前数据库列表: {databases}")

            if Neo4jConfig.DATABASE in databases:
                print(f"\n数据库 '{Neo4jConfig.DATABASE}' 已存在")

                # 询问是否删除重建
                print(f"\n删除现有数据库 '{Neo4jConfig.DATABASE}'...")
                try:
                    session.run(f"DROP DATABASE {Neo4jConfig.DATABASE} IF EXISTS")
                    print(f"✓ 数据库已删除")
                except Exception as e:
                    print(f"警告: {e}")

            # 创建数据库
            print(f"\n创建数据库 '{Neo4jConfig.DATABASE}'...")
            session.run(f"CREATE DATABASE {Neo4jConfig.DATABASE} IF NOT EXISTS")
            print(f"✓ 数据库创建成功")

        # 测试连接到新数据库
        print(f"\n测试连接到数据库 '{Neo4jConfig.DATABASE}'...")
        with driver.session(database=Neo4jConfig.DATABASE) as session:
            result = session.run("RETURN 1 AS test")
            record = result.single()
            if record and record['test'] == 1:
                print("✓ 连接测试成功！")

        driver.close()

        print("\n" + "=" * 60)
        print("数据库创建完成")
        print("=" * 60)
        print(f"\n可以开始构建知识图谱了:")
        print(f"  python build_graph.py")

    except Exception as e:
        print(f"\n错误: {e}")
        print("\n请检查:")
        print("  1. Neo4j服务是否运行")
        print("  2. 连接信息是否正确")
        print("  3. 用户是否有创建数据库的权限")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    create_database()
