"""
Embedding服务客户端
"""
import logging
from typing import List, Optional
import httpx

logger = logging.getLogger(__name__)


class EmbeddingClient:
    """Embedding服务客户端"""

    def __init__(
        self,
        service_url: str = "http://192.168.33.10:5000",
        timeout: int = 5
    ):
        """
        初始化Embedding客户端

        Args:
            service_url: Embedding服务URL
            timeout: 超时时间(秒)
        """
        self.service_url = service_url.rstrip('/')
        self.timeout = timeout
        self._client = httpx.Client(timeout=timeout)
        logger.info(f"[EmbeddingClient] Embedding client initialized: {service_url}")

    def embed_text(self, text: str) -> Optional[List[float]]:
        """
        获取文本向量

        Args:
            text: 输入文本

        Returns:
            向量列表
        """
        try:
            logger.debug(f"[EmbeddingClient] Embedding text: {text[:100]}...")

            response = self._client.post(
                f"{self.service_url}/embed",
                json={"text": text}
            )
            response.raise_for_status()

            result = response.json()
            embedding = result.get("embedding", [])

            logger.info(f"[EmbeddingClient] Embedding generated - dimension={len(embedding)}")
            return embedding

        except httpx.HTTPStatusError as e:
            logger.error(f"[EmbeddingClient] HTTP error: {e.response.status_code} - {e.response.text}")
            return None
        except httpx.RequestError as e:
            logger.error(f"[EmbeddingClient] Request error: {e}")
            return None
        except Exception as e:
            logger.error(f"[EmbeddingClient] Failed to embed text: {e}", exc_info=True)
            return None

    def embed_texts(self, texts: List[str]) -> Optional[List[List[float]]]:
        """
        批量获取文本向量

        Args:
            texts: 输入文本列表

        Returns:
            向量列表的列表
        """
        try:
            logger.debug(f"[EmbeddingClient] Batch embedding {len(texts)} texts")

            response = self._client.post(
                f"{self.service_url}/embed_batch",
                json={"texts": texts}
            )
            response.raise_for_status()

            result = response.json()
            embeddings = result.get("embeddings", [])

            logger.info(f"[EmbeddingClient] Batch embedding completed - count={len(embeddings)}")
            return embeddings

        except httpx.HTTPStatusError as e:
            logger.error(f"[EmbeddingClient] HTTP error: {e.response.status_code} - {e.response.text}")
            return None
        except httpx.RequestError as e:
            logger.error(f"[EmbeddingClient] Request error: {e}")
            return None
        except Exception as e:
            logger.error(f"[EmbeddingClient] Failed to batch embed texts: {e}", exc_info=True)
            return None

    def test_connection(self) -> bool:
        """测试服务连接"""
        try:
            response = self._client.get(f"{self.service_url}/health")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"[EmbeddingClient] Connection test failed: {e}")
            return False

    def close(self):
        """关闭客户端"""
        self._client.close()
        logger.info("[EmbeddingClient] Client closed")
