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
