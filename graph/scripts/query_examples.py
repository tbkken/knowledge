"""
知识图谱查询示例
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from graph_query import GraphQuery
import json

def print_products(products, title):
    """打印产品列表"""
    print(f"\n{title}")
    print("-" * 80)
    if not products:
        print("  (无数据)")
        return

    for i, item in enumerate(products, 1):
        p = item.get('p') or item.get('similar') or item.get('competitor')
        if p:
            print(f"{i}. {p['name']} - 元{p['price']} - 评分:{p['rating']} - 销量:{p['sales_count']}")
            if 'score' in item:
                print(f"   相似度: {item['score']:.2f}")

def main():
    """主函数"""
    query = GraphQuery()

    try:
        print("=" * 80)
        print("知识图谱查询示例")
        print("=" * 80)

        # 1. 查询某个类别的产品
        print("\n[示例 1] 查询手机类别的Top 10产品")
        products = query.get_products_by_category("手机", limit=10)
        print_products(products, "手机类Top 10（按评分和销量排序）")

        # 2. 查询价格区间产品
        print("\n[示例 2] 查询5000-8000元价格区间的产品")
        products = query.get_products_by_price_range(5000, 8000)
        print_products(products[:10], "5000-8000元价格区间产品")

        # 3. 查询相似产品
        print("\n[示例 3] 查询相似产品（以product_id=1为例）")
        similar = query.get_similar_products(1, limit=5)
        print_products(similar, "相似产品推荐")

        # 4. 查询竞品
        print("\n[示例 4] 查询竞品（以product_id=1为例）")
        competitors = query.get_competing_products(1)
        print_products(competitors[:5], "竞品列表")

        # 5. 查询高评分产品
        print("\n[示例 5] 全站高评分Top 10产品")
        top_rated = query.get_top_rated_products(limit=10)
        print_products(top_rated, "高评分Top 10")

        # 6. 查询热销产品
        print("\n[示例 6] 全站热销Top 10产品")
        hot_products = query.get_hot_products(limit=10)
        print_products(hot_products, "热销Top 10")

        # 7. 类别统计
        print("\n[示例 7] 类别统计信息")
        print("-" * 80)
        category_stats = query.get_category_statistics()
        for stat in category_stats:
            print(f"{stat['category']}: {stat['product_count']}个产品, "
                  f"平均价格元{stat['avg_price']}, "
                  f"平均评分{stat['avg_rating']}, "
                  f"总销量{stat['total_sales']}")

        # 8. 价格区间分布
        print("\n[示例 8] 价格区间分布")
        print("-" * 80)
        price_dist = query.get_price_range_distribution()
        for dist in price_dist:
            print(f"{dist['price_range']} (元{dist['min_price']}-元{dist['max_price']}): "
                  f"{dist['product_count']}个产品")

        # 9. 关键词搜索
        print("\n[示例 9] 关键词搜索: 'Mate'")
        search_results = query.search_products("Mate", limit=10)
        print_products(search_results, "搜索结果")

        # 10. 产品推荐
        print("\n[示例 10] 产品推荐（以product_id=1为例）")
        recommendations = query.recommend_products(1, limit=5)
        print_products(recommendations, "推荐产品")

        print("\n" + "=" * 80)
        print("查询示例完成")
        print("=" * 80)

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()

    finally:
        query.close()

if __name__ == "__main__":
    main()
