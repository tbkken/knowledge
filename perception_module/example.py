"""
感知输入模块使用示例 - 多场景测试
"""
import json
from datetime import datetime
from perception_module import (
    Config,
    PerceptionPipeline,
    PerceptionRequest,
    InputInfo,
    InputContent
)


# 测试用例集合 - 覆盖所有10个场景
TEST_CASES = [
    # 1. 商品参数查询
    {
        "name": "商品参数查询",
        "input": "我想了解华为 X7 的参数",
        "expected_scenario": "product_spec_query"
    },
    {
        "name": "商品参数查询 - 具体属性",
        "input": "小米14的摄像头怎么样",
        "expected_scenario": "product_spec_query"
    },

    # 2. 价格查询
    {
        "name": "价格查询",
        "input": "华为 X7 多少钱",
        "expected_scenario": "price_query"
    },
    {
        "name": "价格查询 - 指定平台",
        "input": "iPhone 15 Pro在京东卖多少钱",
        "expected_scenario": "price_query"
    },

    # 3. 手机比价
    {
        "name": "手机比价",
        "input": "华为 X7 在哪个平台买最便宜",
        "expected_scenario": "phone_price_comparison"
    },
    {
        "name": "手机比价 - 多平台",
        "input": "帮我比较一下小米14在京东和淘宝的价格",
        "expected_scenario": "phone_price_comparison"
    },

    # 4. 商品对比
    {
        "name": "商品对比",
        "input": "华为 X7 和小米14哪个好",
        "expected_scenario": "product_comparison"
    },
    {
        "name": "商品对比 - 具体维度",
        "input": "iPhone 15和iPhone 15 Pro拍照有什么区别",
        "expected_scenario": "product_comparison"
    },

    # 5. 商品介绍
    {
        "name": "商品介绍",
        "input": "华为 X7 怎么样",
        "expected_scenario": "product_introduction"
    },
    {
        "name": "商品介绍 - 特点",
        "input": "给我介绍一下小米14的亮点",
        "expected_scenario": "product_introduction"
    },

    # 6. 使用场景推荐
    {
        "name": "使用场景推荐 - 游戏",
        "input": "推荐一款适合玩游戏的手机",
        "expected_scenario": "usage_scenario"
    },
    {
        "name": "使用场景推荐 - 拍照",
        "input": "哪款手机拍照比较好",
        "expected_scenario": "usage_scenario"
    },
    {
        "name": "使用场景推荐 - 老人",
        "input": "适合老人用的手机有哪些",
        "expected_scenario": "usage_scenario"
    },

    # 7. 库存查询
    {
        "name": "库存查询",
        "input": "华为 X7 还有货吗",
        "expected_scenario": "stock_query"
    },
    {
        "name": "库存查询 - 指定颜色",
        "input": "小米14黑色在京东有现货吗",
        "expected_scenario": "stock_query"
    },

    # 8. 促销活动查询
    {
        "name": "促销活动查询",
        "input": "华为 X7 有什么优惠活动",
        "expected_scenario": "promotion_query"
    },
    {
        "name": "促销活动查询 - 优惠券",
        "input": "iPhone 15 Pro有优惠券吗",
        "expected_scenario": "promotion_query"
    },

    # 9. 品牌信息查询
    {
        "name": "品牌信息查询",
        "input": "华为品牌怎么样",
        "expected_scenario": "brand_info_query"
    },
    {
        "name": "品牌信息查询 - 产品线",
        "input": "小米有哪些手机系列",
        "expected_scenario": "brand_info_query"
    },

    # 10. 购买建议
    {
        "name": "购买建议 - 预算",
        "input": "3000-4000元买什么手机好",
        "expected_scenario": "purchase_recommendation"
    },
    {
        "name": "购买建议 - 性价比",
        "input": "帮我推荐一款性价比高的手机",
        "expected_scenario": "purchase_recommendation"
    },
    {
        "name": "购买建议 - 对比选择",
        "input": "华为和小米哪个更值得买",
        "expected_scenario": "purchase_recommendation"
    },
]


def print_separator(title="", width=80):
    """打印分隔线"""
    if title:
        print(f"\n{'='*width}")
        print(f"{title:^{width}}")
        print(f"{'='*width}\n")
    else:
        print(f"{'='*width}")


def print_result(test_case, response, test_num, total_tests):
    """打印测试结果"""
    print(f"\n[测试 {test_num}/{total_tests}] {test_case['name']}")
    print(f"  输入: {test_case['input']}")
    print(f"  预期场景: {test_case['expected_scenario']}")

    if response.status.value == "READY":
        identified_scenarios = [s.scenario_id for s in response.execution_plan]
        print(f"  识别场景: {', '.join(identified_scenarios)}")

        # 检查是否识别正确
        if test_case['expected_scenario'] in identified_scenarios:
            print(f"  结果: [正确] 识别正确")
            is_correct = True
        else:
            print(f"  结果: [错误] 识别错误")
            is_correct = False

        # 显示槽位信息
        for scenario in response.execution_plan:
            if scenario.slots:
                print(f"  槽位:")
                for slot_name, slot_value in scenario.slots.items():
                    if not slot_name.startswith("_linking_"):
                        source = scenario.slot_sources[slot_name].source.value if slot_name in scenario.slot_sources else "unknown"
                        confidence = scenario.slot_sources[slot_name].confidence if slot_name in scenario.slot_sources else 0
                        print(f"    - {slot_name}: {slot_value} (来源: {source}, 置信度: {confidence:.2f})")

    elif response.status.value == "NEED_CLARIFICATION":
        print(f"  结果: 需要澄清")
        print(f"  消息: {response.clarification_context.message}")
        is_correct = False

    elif response.status.value == "ERROR":
        print(f"  结果: 错误")
        for error in response.errors:
            print(f"  [{error.code}] {error.message}")
        is_correct = False

    else:
        print(f"  结果: {response.status.value}")
        is_correct = False

    print(f"  耗时: {response.trace.perception_latency_ms}ms")

    return is_correct


def main():
    """主函数"""
    print_separator("感知输入模块 - 多场景意图识别测试")

    # 1. 初始化配置和Pipeline
    print("正在初始化感知输入模块...")
    config = Config()
    pipeline = PerceptionPipeline(config)
    print("感知输入模块初始化完成！")

    # 2. 运行所有测试用例
    total_tests = len(TEST_CASES)
    correct_count = 0

    print(f"\n开始运行 {total_tests} 个测试用例...\n")

    for idx, test_case in enumerate(TEST_CASES, 1):
        # 创建请求
        request = PerceptionRequest(
            request_id=f"test_{datetime.now().timestamp()}_{idx}",
            session_id=f"test_session_{idx}",
            user_id="test_user_001",
            input=InputInfo(
                modality="text",
                content=InputContent(
                    text=test_case["input"]
                )
            )
        )

        # 处理请求
        response = pipeline.process(request)

        # 打印结果
        is_correct = print_result(test_case, response, idx, total_tests)
        if is_correct:
            correct_count += 1

    # 3. 统计结果
    print_separator("测试结果统计")
    accuracy = (correct_count / total_tests) * 100
    print(f"总测试数: {total_tests}")
    print(f"识别正确: {correct_count}")
    print(f"识别错误: {total_tests - correct_count}")
    print(f"准确率: {accuracy:.1f}%")

    # 4. 性能统计
    print("\n性能统计:")
    print(f"平均耗时: 需要查看日志文件进行详细分析")

    # 5. 清理资源
    pipeline.close()
    print_separator("测试完成")


if __name__ == "__main__":
    main()
