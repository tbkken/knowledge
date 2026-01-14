"""
Milvus向量检索客户端
"""
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class MilvusClient:
    """Milvus向量检索客户端"""

    MCP_TOOL_COLLECTION = "mcp_tools"
    A2A_AGENT_COLLECTION = "a2a_agents"

    def __init__(
        self,
        host: str = "192.168.33.10",
        port: int = 19530,
        user: str = "root",
        password: str = "Milvus"
    ):
        """
        初始化Milvus客户端

        Args:
            host: Milvus主机地址
            port: Milvus端口
            user: 用户名
            password: 密码
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self._connected = False
        self._connect()

    def _connect(self):
        """建立连接"""
        try:
            from pymilvus import connections, utility

            connections.connect(
                alias="default",
                host=self.host,
                port=str(self.port),
                user=self.user,
                password=self.password
            )
            self._connected = True
            logger.info(f"[MilvusClient] Connected to Milvus: {self.host}:{self.port}")

            # 检查集合是否存在
            if utility.has_collection(self.MCP_TOOL_COLLECTION):
                logger.info(f"[MilvusClient] Collection '{self.MCP_TOOL_COLLECTION}' exists")
            else:
                logger.warning(f"[MilvusClient] Collection '{self.MCP_TOOL_COLLECTION}' does not exist")

            if utility.has_collection(self.A2A_AGENT_COLLECTION):
                logger.info(f"[MilvusClient] Collection '{self.A2A_AGENT_COLLECTION}' exists")
            else:
                logger.warning(f"[MilvusClient] Collection '{self.A2A_AGENT_COLLECTION}' does not exist")

        except Exception as e:
            logger.warning(f"[MilvusClient] Failed to connect to Milvus: {e}")
            self._connected = False

    def search_mcp_tools(
        self,
        query_embedding: List[float],
        top_k: int = 100,
        filters: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索MCP工具

        Args:
            query_embedding: 查询向量
            top_k: 返回数量
            filters: 过滤条件（Milvus表达式）

        Returns:
            搜索结果列表 [{id, distance, ...}, ...]
        """
        if not self._connected:
            logger.warning("[MilvusClient] Not connected to Milvus, returning empty results")
            return []

        try:
            from pymilvus import Collection

            collection = Collection(self.MCP_TOOL_COLLECTION)
            collection.load()

            search_params = {
                "metric_type": "IP",  # 内积相似度
                "params": {"nprobe": 10}
            }

            results = collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=filters,
                output_fields=["tool_id"]
            )

            search_results = []
            for hits in results:
                for hit in hits:
                    search_results.append({
                        "id": hit.id,
                        "tool_id": hit.entity.get("tool_id"),
                        "distance": hit.distance
                    })

            logger.info(f"[MilvusClient] MCP tool search completed - results_count={len(search_results)}")
            return search_results

        except Exception as e:
            logger.error(f"[MilvusClient] MCP tool search failed: {e}", exc_info=True)
            return []

    def search_agents(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        filters: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索Agent

        Args:
            query_embedding: 查询向量
            top_k: 返回数量
            filters: 过滤条件

        Returns:
            搜索结果列表
        """
        if not self._connected:
            logger.warning("[MilvusClient] Not connected to Milvus, returning empty results")
            return []

        try:
            from pymilvus import Collection

            collection = Collection(self.A2A_AGENT_COLLECTION)
            collection.load()

            search_params = {
                "metric_type": "IP",
                "params": {"nprobe": 10}
            }

            results = collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=filters,
                output_fields=["agent_id"]
            )

            search_results = []
            for hits in results:
                for hit in hits:
                    search_results.append({
                        "id": hit.id,
                        "agent_id": hit.entity.get("agent_id"),
                        "distance": hit.distance
                    })

            logger.info(f"[MilvusClient] Agent search completed - results_count={len(search_results)}")
            return search_results

        except Exception as e:
            logger.error(f"[MilvusClient] Agent search failed: {e}", exc_info=True)
            return []

    def insert_mcp_tool(
        self,
        tool_id: str,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        插入MCP工具向量

        Args:
            tool_id: 工具ID
            embedding: 向量
            metadata: 元数据

        Returns:
            是否插入成功
        """
        if not self._connected:
            logger.warning("[MilvusClient] Not connected to Milvus")
            return False

        try:
            from pymilvus import Collection

            collection = Collection(self.MCP_TOOL_COLLECTION)

            entities = [
                [tool_id],
                [embedding]
            ]

            collection.insert(entities)
            collection.flush()

            logger.info(f"[MilvusClient] MCP tool inserted - tool_id={tool_id}")
            return True

        except Exception as e:
            logger.error(f"[MilvusClient] Failed to insert MCP tool - tool_id={tool_id}, error={e}", exc_info=True)
            return False

    def insert_agent(
        self,
        agent_id: str,
        embedding: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        插入Agent向量

        Args:
            agent_id: Agent ID
            embedding: 向量
            metadata: 元数据

        Returns:
            是否插入成功
        """
        if not self._connected:
            logger.warning("[MilvusClient] Not connected to Milvus")
            return False

        try:
            from pymilvus import Collection

            collection = Collection(self.A2A_AGENT_COLLECTION)

            entities = [
                [agent_id],
                [embedding]
            ]

            collection.insert(entities)
            collection.flush()

            logger.info(f"[MilvusClient] Agent inserted - agent_id={agent_id}")
            return True

        except Exception as e:
            logger.error(f"[MilvusClient] Failed to insert agent - agent_id={agent_id}, error={e}", exc_info=True)
            return False

    def test_connection(self) -> bool:
        """测试连接"""
        return self._connected

    def close(self):
        """关闭连接"""
        try:
            if self._connected:
                from pymilvus import connections
                connections.disconnect("default")
                self._connected = False
                logger.info("[MilvusClient] Milvus connection closed")
        except Exception as e:
            logger.error(f"[MilvusClient] Failed to close connection: {e}")
