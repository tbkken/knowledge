"""
Pipeline测试用例
"""
import unittest
from datetime import datetime
from perception_module import (
    Config,
    PerceptionPipeline,
    PerceptionRequest,
    PerceptionStatus,
    InputInfo,
    InputContent
)


class TestPerceptionPipeline(unittest.TestCase):
    """测试感知流水线"""

    @classmethod
    def setUpClass(cls):
        """初始化测试环境"""
        cls.config = Config()
        cls.pipeline = PerceptionPipeline(cls.config)

    @classmethod
    def tearDownClass(cls):
        """清理测试环境"""
        cls.pipeline.close()

    def test_simple_query(self):
        """测试简单查询"""
        request = PerceptionRequest(
            request_id=f"test_{datetime.now().timestamp()}",
            session_id="test_session_001",
            user_id="test_user_001",
            input=InputInfo(
                modality="text",
                content=InputContent(
                    text="我想了解华为 X7 的参数"
                )
            )
        )

        response = self.pipeline.process(request)

        self.assertIsNotNone(response)
        self.assertEqual(response.request_id, request.request_id)
        self.assertIn(response.status, [PerceptionStatus.READY, PerceptionStatus.NEED_CLARIFICATION])

        print(f"\n测试结果:")
        print(f"状态: {response.status}")
        print(f"执行计划: {len(response.execution_plan)} 个场景")
        print(f"耗时: {response.trace.perception_latency_ms}ms")

    def test_price_comparison(self):
        """测试价格比较"""
        request = PerceptionRequest(
            request_id=f"test_{datetime.now().timestamp()}",
            session_id="test_session_002",
            user_id="test_user_002",
            input=InputInfo(
                modality="text",
                content=InputContent(
                    text="华为 X7 在哪个平台买最便宜"
                )
            )
        )

        response = self.pipeline.process(request)

        self.assertIsNotNone(response)
        print(f"\n价格比较测试:")
        print(f"状态: {response.status}")
        if response.execution_plan:
            print(f"场景: {response.execution_plan[0].scenario_id}")


if __name__ == "__main__":
    unittest.main()
