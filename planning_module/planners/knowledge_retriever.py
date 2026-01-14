"""
知识检索服务 - REQ-TP-05
"""
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import httpx

from ..models import ScenarioContext, Task

logger = logging.getLogger(__name__)


class KnowledgeResult(BaseModel):
    """知识检索结果"""
    doc_id: str = Field(..., description="文档ID")
    content: str = Field(..., description="文档内容")
    score: float = Field(..., description="相关性得分")
    source: str = Field(..., description="来源")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")


class KnowledgeRetriever:
    """知识检索服务"""

    def __init__(
        self,
        knowledge_service_url: str = "http://192.168.33.10:8002/api/v1/knowledge/search",
        timeout: int = 2000
    ):
        """
        初始化知识检索服务

        Args:
            knowledge_service_url: 知识检索服务URL
            timeout: 超时时间(毫秒)
        """
        self.knowledge_service_url = knowledge_service_url
        self.timeout = timeout / 1000  # 转换为秒
        self._client = httpx.Client(timeout=self.timeout)
        logger.info(f"[KnowledgeRetriever] Knowledge retriever initialized: {knowledge_service_url}")

    def search(
        self,
        query: str,
        scenario: ScenarioContext,
        top_k: int = 5,
        filters: Optional[Dict[str, List[str]]] = None
    ) -> List[KnowledgeResult]:
        """
        调用知识检索服务 - REQ-TP-05-01

        Args:
            query: 查询文本
            scenario: 场景上下文
            top_k: 返回数量
            filters: 过滤条件

        Returns:
            知识检索结果列表
        """
        logger.info(f"[KnowledgeRetriever] Searching knowledge - query={query[:50]}..., scenario={scenario.scenario_id}")

        try:
            # 构建请求
            request_body = self._build_search_query(query, scenario, filters, top_k)

            # 调用服务
            response = self._client.post(
                self.knowledge_service_url,
                json=request_body
            )
            response.raise_for_status()

            # 解析结果
            result_data = response.json()
            results = []

            for item in result_data.get("results", []):
                results.append(KnowledgeResult(
                    doc_id=item.get("doc_id", ""),
                    content=item.get("content", ""),
                    score=item.get("score", 0.0),
                    source=item.get("source", ""),
                    metadata=item.get("metadata", {})
                ))

            # 融合多路召回结果
            results = self._merge_results(results)

            logger.info(f"[KnowledgeRetriever] Found {len(results)} knowledge results")
            return results

        except httpx.HTTPStatusError as e:
            logger.error(f"[KnowledgeRetriever] HTTP error: {e.response.status_code}")
            return []
        except httpx.RequestError as e:
            logger.error(f"[KnowledgeRetriever] Request error: {e}")
            return []
        except Exception as e:
            logger.error(f"[KnowledgeRetriever] Search failed: {e}", exc_info=True)
            return []

    def _build_search_query(
        self,
        query: str,
        scenario: ScenarioContext,
        filters: Optional[Dict[str, List[str]]],
        top_k: int
    ) -> Dict[str, Any]:
        """构建检索请求"""
        # 增强查询
        enhanced_query = query

        # 添加槽位信息
        if scenario.slots:
            slot_values = [str(v) for v in scenario.slots.values() if v]
            if slot_values:
                enhanced_query += " " + " ".join(slot_values[:3])

        request_body = {
            "query": enhanced_query,
            "query_type": "semantic",
            "top_k": top_k,
            "rerank": True
        }

        # 添加过滤条件
        if filters:
            request_body["filters"] = filters
        else:
            # 默认过滤条件
            request_body["filters"] = {
                "category": self._infer_categories(scenario)
            }

        return request_body

    def _infer_categories(self, scenario: ScenarioContext) -> List[str]:
        """推断知识分类"""
        # 根据场景推断可能需要的知识类型
        category_mapping = {
            "product_spec_query": ["product", "specs"],
            "phone_price_comparison": ["product", "price"],
            "promotion_query": ["promotion", "discount"],
            "stock_query": ["inventory", "stock"],
            "purchase_recommendation": ["recommendation", "product"],
        }

        return category_mapping.get(scenario.scenario_id, ["product"])

    def _merge_results(
        self,
        results: List[KnowledgeResult]
    ) -> List[KnowledgeResult]:
        """
        融合多路召回结果 - REQ-TP-05-02

        Args:
            results: 原始结果列表

        Returns:
            去重和排序后的结果
        """
        if not results:
            return []

        # 按doc_id去重，保留得分最高的
        unique_results = {}
        for result in results:
            if result.doc_id not in unique_results:
                unique_results[result.doc_id] = result
            elif result.score > unique_results[result.doc_id].score:
                unique_results[result.doc_id] = result

        # 按得分排序
        sorted_results = sorted(
            unique_results.values(),
            key=lambda x: x.score,
            reverse=True
        )

        return sorted_results

    def inject_knowledge(
        self,
        task: Task,
        knowledge_results: List[KnowledgeResult]
    ) -> Task:
        """
        知识注入 - REQ-TP-05-03

        Args:
            task: 任务
            knowledge_results: 知识检索结果

        Returns:
            注入知识后的任务
        """
        if not knowledge_results:
            return task

        # 将知识添加到任务的输入参数中
        knowledge_context = []
        for result in knowledge_results[:3]:  # 最多注入3条知识
            knowledge_context.append({
                "content": result.content,
                "source": result.source,
                "score": result.score
            })

        # 添加到输入参数
        task.input_params["_knowledge_context"] = knowledge_context

        logger.debug(f"[KnowledgeRetriever] Injected {len(knowledge_context)} knowledge items to task {task.task_id}")
        return task

    def close(self):
        """关闭客户端"""
        self._client.close()
        logger.info("[KnowledgeRetriever] Client closed")
