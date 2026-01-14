"""
知识图谱构建主脚本
"""
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_processor import DataProcessor
from graph_builder import GraphBuilder
import json

def main():
    """主函数"""
    print("=" * 60)
    print("华为产品知识图谱构建系统")
    print("=" * 60)

    # 1. 数据处理
    print("\n[步骤 1] 数据处理")
    print("-" * 60)
    data_file = os.path.join(os.path.dirname(__file__), '..', '..', 'data.xlsx')
    processor = DataProcessor(data_file)
    df = processor.process()

    # 显示统计信息
    stats = processor.get_statistics()
    print(f"\n数据统计:")
    print(f"  总产品数: {stats['total_products']}")
    print(f"  类别数: {stats['categories']}")
    print(f"  品牌数: {stats['brands']}")
    print(f"  价格范围: {stats['price_range']['min']} - {stats['price_range']['max']} 元")
    print(f"  平均价格: {stats['price_range']['avg']:.2f} 元")
    print(f"  评分范围: {stats['rating_range']['min']} - {stats['rating_range']['max']}")
    print(f"  平均评分: {stats['rating_range']['avg']:.2f}")

    # 2. 构建图谱
    print("\n[步骤 2] 构建知识图谱")
    print("-" * 60)
    builder = GraphBuilder()

    try:
        builder.build_graph(df)

        # 3. 图谱统计
        print("\n[步骤 3] 图谱统计")
        print("-" * 60)
        graph_stats = builder.get_graph_statistics()

        print(f"\n节点统计:")
        for label, count in graph_stats['nodes'].items():
            print(f"  {label}: {count}")

        print(f"\n关系统计:")
        for rel_type, count in graph_stats['relationships'].items():
            print(f"  {rel_type}: {count}")

        print(f"\n总计:")
        print(f"  总节点数: {graph_stats['total_nodes']}")
        print(f"  总关系数: {graph_stats['total_relationships']}")

        # 保存统计信息
        output_dir = os.path.join(os.path.dirname(__file__), '..', 'output')
        os.makedirs(output_dir, exist_ok=True)

        with open(os.path.join(output_dir, 'graph_statistics.json'), 'w', encoding='utf-8') as f:
            json.dump(graph_stats, f, ensure_ascii=False, indent=2)

        print(f"\n✓ 统计信息已保存到: {output_dir}/graph_statistics.json")

        print("\n" + "=" * 60)
        print("知识图谱构建完成！")
        print("=" * 60)
        print("\n访问 Neo4j Browser: http://192.168.33.10:7474")
        print("数据库: vmall")
        print("用户名: root")

    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # 关闭连接
        builder.close()

if __name__ == "__main__":
    main()
