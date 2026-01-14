"""
Elasticsearch 索引配置和初始化脚本
"""
import requests
import json
from typing import Dict, Any

ES_HOST = "http://192.168.33.10:9200"
INDEX_NAME = "huawei_products"

# 索引映射配置（使用标准分词器，无需 IK 插件）
INDEX_MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 1,
        "analysis": {
            "analyzer": {
                "chinese_analyzer": {
                    "type": "custom",
                    "tokenizer": "standard",
                    "filter": ["lowercase"]
                },
                "ngram_analyzer": {
                    "type": "custom",
                    "tokenizer": "ngram_tokenizer",
                    "filter": ["lowercase"]
                }
            },
            "tokenizer": {
                "ngram_tokenizer": {
                    "type": "ngram",
                    "min_gram": 2,
                    "max_gram": 3,
                    "token_chars": ["letter", "digit"]
                }
            }
        }
    },
    "mappings": {
        "properties": {
            "product_id": {"type": "integer"},
            "product_name": {
                "type": "text",
                "analyzer": "chinese_analyzer",
                "search_analyzer": "standard",
                "fields": {
                    "keyword": {"type": "keyword"},
                    "suggest": {
                        "type": "completion"
                    },
                    "ngram": {
                        "type": "text",
                        "analyzer": "ngram_analyzer"
                    }
                }
            },
            "category": {
                "type": "keyword",
                "fields": {
                    "text": {
                        "type": "text",
                        "analyzer": "chinese_analyzer"
                    }
                }
            },
            "brand": {"type": "keyword"},
            "price": {"type": "double"},
            "stock": {"type": "integer"},
            "sales_count": {"type": "integer"},
            "rating": {"type": "float"},
            "description": {
                "type": "text",
                "analyzer": "chinese_analyzer",
                "search_analyzer": "standard"
            },
            "created_at": {"type": "date"},
            "updated_at": {"type": "date"},

            # 向量字段
            "name_vector": {
                "type": "dense_vector",
                "dims": 768,
                "index": True,
                "similarity": "cosine"
            },
            "description_vector": {
                "type": "dense_vector",
                "dims": 768,
                "index": True,
                "similarity": "cosine"
            },

            # 搜索统计
            "search_count": {"type": "integer"},
            "click_count": {"type": "integer"}
        }
    }
}

def check_es_connection():
    """检查 ES 连接"""
    try:
        response = requests.get(ES_HOST)
        if response.status_code == 200:
            print(f"✓ Elasticsearch 连接成功: {ES_HOST}")
            print(f"  版本: {response.json()['version']['number']}")
            return True
    except Exception as e:
        print(f"✗ Elasticsearch 连接失败: {e}")
        return False

def delete_index():
    """删除现有索引"""
    try:
        response = requests.delete(f"{ES_HOST}/{INDEX_NAME}")
        if response.status_code == 200:
            print(f"✓ 已删除现有索引: {INDEX_NAME}")
        elif response.status_code == 404:
            print(f"  索引 {INDEX_NAME} 不存在")
        else:
            print(f"✗ 删除索引失败: {response.text}")
    except Exception as e:
        print(f"✗ 删除索引失败: {e}")

def create_index():
    """创建索引"""
    try:
        headers = {"Content-Type": "application/json"}
        response = requests.put(
            f"{ES_HOST}/{INDEX_NAME}",
            headers=headers,
            data=json.dumps(INDEX_MAPPING)
        )

        if response.status_code == 200:
            print(f"✓ 索引创建成功: {INDEX_NAME}")
            return True
        else:
            print(f"✗ 索引创建失败: {response.text}")
            return False
    except Exception as e:
        print(f"✗ 索引创建失败: {e}")
        return False

def create_search_log_index():
    """创建搜索日志索引"""
    log_index = "search_logs"
    log_mapping = {
        "mappings": {
            "properties": {
                "query": {"type": "keyword"},
                "query_text": {
                    "type": "text",
                    "analyzer": "standard"
                },
                "result_count": {"type": "integer"},
                "user_id": {"type": "keyword"},
                "timestamp": {"type": "date"},
                "search_type": {"type": "keyword"},
                "execution_time": {"type": "long"}
            }
        }
    }

    try:
        headers = {"Content-Type": "application/json"}
        response = requests.put(
            f"{ES_HOST}/{log_index}",
            headers=headers,
            data=json.dumps(log_mapping)
        )

        if response.status_code == 200:
            print(f"✓ 搜索日志索引创建成功: {log_index}")
            return True
    except Exception as e:
        print(f"✗ 搜索日志索引创建失败: {e}")
        return False

def get_index_info():
    """获取索引信息"""
    try:
        response = requests.get(f"{ES_HOST}/{INDEX_NAME}")
        if response.status_code == 200:
            print(f"\n索引信息:")
            data = response.json()
            print(f"  字段数量: {len(data[INDEX_NAME]['mappings']['properties'])}")
            print(f"  分片数: {data[INDEX_NAME]['settings']['index']['number_of_shards']}")
            print(f"  副本数: {data[INDEX_NAME]['settings']['index']['number_of_replicas']}")
    except Exception as e:
        print(f"获取索引信息失败: {e}")

def main():
    print("=" * 60)
    print("Elasticsearch 索引配置")
    print("=" * 60)

    # 1. 检查连接
    if not check_es_connection():
        return

    # 2. 删除现有索引
    print("\n步骤 1: 删除现有索引")
    delete_index()

    # 3. 创建新索引
    print("\n步骤 2: 创建商品索引")
    if not create_index():
        return

    # 4. 创建搜索日志索引
    print("\n步骤 3: 创建搜索日志索引")
    create_search_log_index()

    # 5. 获取索引信息
    print("\n步骤 4: 验证索引")
    get_index_info()

    print("\n" + "=" * 60)
    print("✓ 索引配置完成！")
    print("=" * 60)

if __name__ == "__main__":
    main()
