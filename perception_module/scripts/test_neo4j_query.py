# -*- coding: utf-8 -*-
"""
Neo4j Query Capability Test
"""
import sys
sys.path.insert(0, 'C:/Users/fangx/ClaudeCodeProjects/knowledge')

from perception_module.services import Neo4jClient

def test_neo4j_queries():
    """Test Neo4j query functionality"""
    print("=" * 60)
    print("Neo4j Query Capability Test")
    print("=" * 60)

    # Initialize client
    client = Neo4jClient(
        uri="bolt://192.168.33.10:7687",
        user="neo4j",
        password="12345678",
        database="neo4j"
    )

    # Test 1: Connection test
    print("\n[Test 1] Connection Test")
    print("-" * 60)
    if client.test_connection():
        print("[OK] Neo4j connection successful")
    else:
        print("[FAIL] Neo4j connection failed")
        return

    # Test 2: Search product entity
    print("\n[Test 2] Search product: 'Huawei X7'")
    print("-" * 60)
    candidates = client.search_entity("华为 X7", entity_type="product", limit=5)
    print(f"Found {len(candidates)} candidates:")
    for i, c in enumerate(candidates, 1):
        print(f"\nCandidate {i}:")
        print(f"  Entity ID: {c.entity_id}")
        print(f"  Name: {c.name}")
        print(f"  Aliases: {c.aliases}")
        print(f"  Confidence: {c.confidence:.2f}")
        print(f"  Metadata:")
        print(f"    - Brand: {c.metadata.get('brand', 'N/A')}")
        print(f"    - Model: {c.metadata.get('model', 'N/A')}")
        print(f"    - Price: {c.metadata.get('price', 'N/A')}")
        print(f"    - Rating: {c.metadata.get('rating', 'N/A')}")
        print(f"    - Sales: {c.metadata.get('popularity', 'N/A')}")

    # 测试3: 根据ID获取实体
    if candidates:
        print("\n[Test 3] Get Entity by ID")
        print("-" * 60)
        entity_id = candidates[0].entity_id
        print(f"Query entity ID: {entity_id}")
        entity = client.get_entity_by_id(entity_id)
        if entity:
            print("[OK] Entity retrieved successfully:")
            print(f"  Name: {entity.name}")
            print(f"  Confidence: {entity.confidence:.2f}")
            print(f"  Metadata: {entity.metadata}")
        else:
            print("[FAIL] Entity not found")

    # 测试4: 搜索品牌
    print("\n[Test 4] Search Brand: 'Huawei'")
    print("-" * 60)
    brands = client.search_entity("华为", entity_type="brand", limit=5)
    print(f"Found {len(brands)} brand candidates:")
    for i, b in enumerate(brands, 1):
        print(f"\nBrand {i}:")
        print(f"  Entity ID: {b.entity_id}")
        print(f"  Name: {b.name}")
        print(f"  Popularity: {b.metadata.get('popularity', 'N/A')}")

    # 测试5: 获取产品详情
    if candidates:
        print("\n[Test 5] Get Product Details")
        print("-" * 60)
        product_id = int(candidates[0].entity_id)
        details = client.get_product_details(product_id)
        if details:
            print("[OK] Product details retrieved successfully:")
            for key, value in details.items():
                print(f"  {key}: {value}")
        else:
            print("[FAIL] Product details not found")

    # 测试6: 搜索相似产品
    if candidates:
        print("\n[Test 6] Search Similar Products")
        print("-" * 60)
        product_id = int(candidates[0].entity_id)
        similar = client.search_similar_products(product_id, limit=3)
        print(f"Found {len(similar)} similar products:")
        for i, s in enumerate(similar, 1):
            print(f"\nSimilar Product {i}:")
            print(f"  Product ID: {s.get('product_id', 'N/A')}")
            print(f"  Name: {s.get('name', 'N/A')}")
            print(f"  Price: {s.get('price', 'N/A')}")
            print(f"  Rating: {s.get('rating', 'N/A')}")
            print(f"  Similarity: {s.get('similarity', 'N/A')}")

    # 关闭连接
    client.close()
    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_neo4j_queries()