"""
数据同步脚本
将 MySQL 商品数据同步到 Elasticsearch，并生成向量
"""
import requests
import json
import mysql.connector
from typing import List, Dict
import sys

# 配置
MYSQL_CONFIG = {
    'host': '192.168.33.10',
    'port': 3306,
    'user': 'root',
    'password': '123456',
    'database': 'huawei_mall'
}

ES_HOST = "http://192.168.33.10:9200"
ES_INDEX = "huawei_products"
EMBEDDING_SERVICE = "http://localhost:5000"

def get_mysql_connection():
    """获取 MySQL 连接"""
    return mysql.connector.connect(**MYSQL_CONFIG)

def fetch_products() -> List[Dict]:
    """从 MySQL 获取所有商品"""
    print("正在从 MySQL 读取商品数据...")
    conn = get_mysql_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT
            p.product_id, p.product_name, p.category, p.brand,
            p.price, p.stock, p.sales_count, p.rating,
            p.created_at, p.updated_at,
            pd.description
        FROM products p
        LEFT JOIN product_details pd ON p.product_id = pd.product_id
        ORDER BY p.product_id
    """

    cursor.execute(query)
    products = cursor.fetchall()

    cursor.close()
    conn.close()

    print(f"✓ 读取到 {len(products)} 个商品")
    return products

def generate_embeddings(texts: List[str], batch_size: int = 50) -> List[List[float]]:
    """批量生成文本向量"""
    all_embeddings = []
    total = len(texts)

    for i in range(0, total, batch_size):
        batch = texts[i:i + batch_size]
        print(f"  生成向量 {i + 1}-{min(i + batch_size, total)}/{total}...", end='\r')

        try:
            response = requests.post(
                f"{EMBEDDING_SERVICE}/embed",
                json={"texts": batch, "normalize": True},
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                all_embeddings.extend(data['embeddings'])
            else:
                print(f"\n✗ Embedding 服务错误: {response.text}")
                sys.exit(1)

        except Exception as e:
            print(f"\n✗ 调用 Embedding 服务失败: {e}")
            sys.exit(1)

    print()
    return all_embeddings

def check_embedding_service():
    """检查 Embedding 服务是否可用"""
    print("检查 Embedding 服务...")
    try:
        response = requests.get(f"{EMBEDDING_SERVICE}/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Embedding 服务正常")
            print(f"  模型: {data.get('model')}")
            print(f"  维度: {data.get('dimension')}")
            return True
        else:
            print(f"✗ Embedding 服务返回错误: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ 无法连接 Embedding 服务: {e}")
        print(f"  请确保服务已启动: cd embedding-service && python app.py")
        return False

def check_elasticsearch():
    """检查 Elasticsearch 是否可用"""
    print("检查 Elasticsearch...")
    try:
        response = requests.get(ES_HOST, timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Elasticsearch 正常")
            print(f"  版本: {data['version']['number']}")
            return True
        else:
            print(f"✗ Elasticsearch 返回错误: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ 无法连接 Elasticsearch: {e}")
        return False

def bulk_index_to_es(documents: List[Dict]):
    """批量索引文档到 Elasticsearch"""
    print(f"正在索引 {len(documents)} 个文档到 Elasticsearch...")

    # 构建 bulk 请求体
    bulk_body = []
    for doc in documents:
        # index 操作
        bulk_body.append(json.dumps({
            "index": {
                "_index": ES_INDEX,
                "_id": str(doc['product_id'])
            }
        }))
        # 文档数据
        bulk_body.append(json.dumps(doc, default=str))

    bulk_data = '\n'.join(bulk_body) + '\n'

    # 发送 bulk 请求
    try:
        response = requests.post(
            f"{ES_HOST}/_bulk",
            headers={"Content-Type": "application/x-ndjson"},
            data=bulk_data.encode('utf-8'),
            timeout=120
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('errors'):
                error_count = sum(1 for item in result['items'] if 'error' in item.get('index', {}))
                print(f"⚠ 索引完成，但有 {error_count} 个文档失败")
                # 打印第一个错误
                for item in result['items']:
                    if 'error' in item.get('index', {}):
                        print(f"  错误示例: {item['index']['error']}")
                        break
            else:
                print(f"✓ 成功索引 {len(documents)} 个文档")
            return True
        else:
            print(f"✗ 索引失败: {response.text}")
            return False

    except Exception as e:
        print(f"✗ 索引失败: {e}")
        return False

def main():
    print("=" * 70)
    print("MySQL → Elasticsearch 数据同步脚本")
    print("=" * 70)
    print()

    # 1. 检查服务
    print("步骤 1: 检查服务状态")
    print("-" * 70)

    if not check_elasticsearch():
        sys.exit(1)

    if not check_embedding_service():
        sys.exit(1)

    print()

    # 2. 读取商品数据
    print("步骤 2: 读取商品数据")
    print("-" * 70)
    products = fetch_products()
    print()

    # 3. 生成向量
    print("步骤 3: 生成商品向量")
    print("-" * 70)

    print("正在生成商品名称向量...")
    product_names = [p['product_name'] for p in products]
    name_vectors = generate_embeddings(product_names)
    print(f"✓ 生成了 {len(name_vectors)} 个名称向量")

    print("\n正在生成商品描述向量...")
    descriptions = [p.get('description') or '' for p in products]
    description_vectors = generate_embeddings(descriptions)
    print(f"✓ 生成了 {len(description_vectors)} 个描述向量")
    print()

    # 4. 构建文档
    print("步骤 4: 构建 Elasticsearch 文档")
    print("-" * 70)
    documents = []
    for i, product in enumerate(products):
        doc = {
            'product_id': product['product_id'],
            'product_name': product['product_name'],
            'category': product['category'],
            'brand': product['brand'],
            'price': float(product['price']),
            'stock': product['stock'],
            'sales_count': product['sales_count'],
            'rating': float(product['rating']),
            'description': product.get('description'),
            'created_at': product['created_at'].isoformat() if product.get('created_at') else None,
            'updated_at': product['updated_at'].isoformat() if product.get('updated_at') else None,
            'name_vector': name_vectors[i],
            'description_vector': description_vectors[i],
            'search_count': 0,
            'click_count': 0
        }
        documents.append(doc)

    print(f"✓ 构建了 {len(documents)} 个文档")
    print()

    # 5. 索引到 Elasticsearch
    print("步骤 5: 索引到 Elasticsearch")
    print("-" * 70)
    success = bulk_index_to_es(documents)
    print()

    # 6. 验证
    if success:
        print("步骤 6: 验证索引")
        print("-" * 70)
        try:
            response = requests.get(f"{ES_HOST}/{ES_INDEX}/_count")
            if response.status_code == 200:
                count = response.json()['count']
                print(f"✓ 索引中共有 {count} 个文档")

            # 测试搜索
            test_query = {
                "query": {
                    "match": {
                        "product_name": "手机"
                    }
                },
                "size": 1
            }
            response = requests.post(
                f"{ES_HOST}/{ES_INDEX}/_search",
                json=test_query
            )
            if response.status_code == 200:
                hits = response.json()['hits']['total']['value']
                print(f"✓ 测试搜索 '手机' 返回 {hits} 个结果")
        except Exception as e:
            print(f"⚠ 验证失败: {e}")

    print()
    print("=" * 70)
    if success:
        print("✓ 数据同步完成！")
    else:
        print("✗ 数据同步失败")
    print("=" * 70)

if __name__ == "__main__":
    main()
