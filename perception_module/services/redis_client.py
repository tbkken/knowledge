"""
Redis客户端 - 用于会话状态存储
"""
import json
import logging
from typing import Optional
from redis import Redis, ConnectionPool
from ..models import Blackboard

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis客户端封装"""

    def __init__(self, host: str = "192.168.33.10", port: int = 6379, password: str = "123456", db: int = 0):
        """
        初始化Redis客户端

        Args:
            host: Redis主机地址
            port: Redis端口
            password: Redis密码
            db: 数据库编号
        """
        self.pool = ConnectionPool(
            host=host,
            port=port,
            password=password,
            db=db,
            decode_responses=True,
            max_connections=50
        )
        self.client = Redis(connection_pool=self.pool)
        logger.info(f"Redis client initialized: {host}:{port}")

    def _get_key(self, session_id: str) -> str:
        """获取会话key"""
        return f"perception:session:{session_id}"

    def save_blackboard(self, blackboard: Blackboard) -> bool:
        """
        保存Blackboard到Redis

        Args:
            blackboard: Blackboard对象

        Returns:
            是否保存成功
        """
        try:
            key = self._get_key(blackboard.session_id)
            data = blackboard.model_dump_json()
            self.client.setex(key, blackboard.ttl, data)
            logger.info(f"[RedisClient] Blackboard saved - session_id={blackboard.session_id}, ttl={blackboard.ttl}s, data_size={len(data)} bytes")
            return True
        except Exception as e:
            logger.error(f"[RedisClient] Failed to save blackboard - session_id={blackboard.session_id}, error={e}", exc_info=True)
            return False

    def load_blackboard(self, session_id: str) -> Optional[Blackboard]:
        """
        从Redis加载Blackboard

        Args:
            session_id: 会话ID

        Returns:
            Blackboard对象，不存在则返回None
        """
        try:
            logger.debug(f"[RedisClient] Loading blackboard - session_id={session_id}")
            key = self._get_key(session_id)
            data = self.client.get(key)
            if data:
                blackboard = Blackboard.model_validate_json(data)
                logger.info(f"[RedisClient] Blackboard loaded - session_id={session_id}, history_turns={len(blackboard.history)}, data_size={len(data)} bytes")
                return blackboard
            logger.debug(f"[RedisClient] Blackboard not found - session_id={session_id}")
            return None
        except Exception as e:
            logger.error(f"[RedisClient] Failed to load blackboard - session_id={session_id}, error={e}", exc_info=True)
            return None

    def delete_blackboard(self, session_id: str) -> bool:
        """
        删除Blackboard

        Args:
            session_id: 会话ID

        Returns:
            是否删除成功
        """
        try:
            key = self._get_key(session_id)
            self.client.delete(key)
            logger.debug(f"Blackboard deleted: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete blackboard: {e}")
            return False

    def extend_ttl(self, session_id: str, ttl: int = 1800) -> bool:
        """
        延长会话TTL

        Args:
            session_id: 会话ID
            ttl: 延长的时间（秒）

        Returns:
            是否成功
        """
        try:
            key = self._get_key(session_id)
            self.client.expire(key, ttl)
            return True
        except Exception as e:
            logger.error(f"Failed to extend TTL: {e}")
            return False

    def ping(self) -> bool:
        """测试连接"""
        try:
            return self.client.ping()
        except Exception as e:
            logger.error(f"Redis ping failed: {e}")
            return False

    def close(self):
        """关闭连接"""
        self.client.close()
        logger.info("Redis client closed")
