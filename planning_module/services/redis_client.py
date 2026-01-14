"""
Redis客户端封装
"""
import logging
import json
from typing import Optional
from redis import Redis, ConnectionPool

from ..models import ExecutionPlan

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis客户端封装"""

    def __init__(
        self,
        host: str = "192.168.33.10",
        port: int = 6379,
        password: str = "123456",
        db: int = 0
    ):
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
        logger.info(f"[RedisClient] Redis client initialized: {host}:{port}")

    def _get_plan_key(self, plan_id: str) -> str:
        """获取执行计划的Redis key"""
        return f"planning:plan:{plan_id}"

    def _get_session_key(self, session_id: str) -> str:
        """获取会话的Redis key"""
        return f"planning:session:{session_id}"

    def save_plan(self, plan: ExecutionPlan, ttl: int = 3600) -> bool:
        """
        保存执行计划到Redis

        Args:
            plan: 执行计划
            ttl: 过期时间(秒)，默认1小时

        Returns:
            是否保存成功
        """
        try:
            key = self._get_plan_key(plan.plan_id)
            data = plan.model_dump_json()
            self.client.setex(key, ttl, data)

            # 同时保存到会话索引
            session_key = self._get_session_key(plan.session_id)
            self.client.hset(session_key, plan.plan_id, plan.status.value)
            self.client.expire(session_key, ttl)

            logger.info(f"[RedisClient] Plan saved - plan_id={plan.plan_id}, ttl={ttl}s, data_size={len(data)} bytes")
            return True
        except Exception as e:
            logger.error(f"[RedisClient] Failed to save plan - plan_id={plan.plan_id}, error={e}", exc_info=True)
            return False

    def load_plan(self, plan_id: str) -> Optional[ExecutionPlan]:
        """
        从Redis加载执行计划

        Args:
            plan_id: 计划ID

        Returns:
            执行计划，不存在则返回None
        """
        try:
            logger.debug(f"[RedisClient] Loading plan - plan_id={plan_id}")
            key = self._get_plan_key(plan_id)
            data = self.client.get(key)
            if data:
                plan = ExecutionPlan.model_validate_json(data)
                logger.info(f"[RedisClient] Plan loaded - plan_id={plan_id}, tasks_count={len(plan.tasks)}")
                return plan
            logger.debug(f"[RedisClient] Plan not found - plan_id={plan_id}")
            return None
        except Exception as e:
            logger.error(f"[RedisClient] Failed to load plan - plan_id={plan_id}, error={e}", exc_info=True)
            return None

    def delete_plan(self, plan_id: str) -> bool:
        """
        删除执行计划

        Args:
            plan_id: 计划ID

        Returns:
            是否删除成功
        """
        try:
            key = self._get_plan_key(plan_id)
            result = self.client.delete(key)
            logger.info(f"[RedisClient] Plan deleted - plan_id={plan_id}, result={result}")
            return result > 0
        except Exception as e:
            logger.error(f"[RedisClient] Failed to delete plan - plan_id={plan_id}, error={e}", exc_info=True)
            return False

    def update_plan_status(self, plan_id: str, status: str) -> bool:
        """
        更新计划状态

        Args:
            plan_id: 计划ID
            status: 新状态

        Returns:
            是否更新成功
        """
        try:
            plan = self.load_plan(plan_id)
            if plan:
                from ..models import PlanningStatus
                plan.status = PlanningStatus(status)
                return self.save_plan(plan)
            return False
        except Exception as e:
            logger.error(f"[RedisClient] Failed to update plan status - plan_id={plan_id}, error={e}", exc_info=True)
            return False

    def get_session_plans(self, session_id: str) -> dict:
        """
        获取会话下的所有计划

        Args:
            session_id: 会话ID

        Returns:
            {plan_id: status} 字典
        """
        try:
            session_key = self._get_session_key(session_id)
            return self.client.hgetall(session_key)
        except Exception as e:
            logger.error(f"[RedisClient] Failed to get session plans - session_id={session_id}, error={e}", exc_info=True)
            return {}

    def get(self, key: str) -> Optional[str]:
        """
        获取指定key的值

        Args:
            key: Redis key

        Returns:
            值，不存在则返回None
        """
        try:
            return self.client.get(key)
        except Exception as e:
            logger.error(f"[RedisClient] Failed to get key - key={key}, error={e}", exc_info=True)
            return None

    def set(self, key: str, value: str, ttl: int = 3600) -> bool:
        """
        设置指定key的值

        Args:
            key: Redis key
            value: 值
            ttl: 过期时间(秒)

        Returns:
            是否设置成功
        """
        try:
            self.client.setex(key, ttl, value)
            return True
        except Exception as e:
            logger.error(f"[RedisClient] Failed to set key - key={key}, error={e}", exc_info=True)
            return False

    def test_connection(self) -> bool:
        """测试连接"""
        try:
            self.client.ping()
            return True
        except Exception as e:
            logger.error(f"[RedisClient] Connection test failed: {e}")
            return False

    def close(self):
        """关闭连接"""
        try:
            self.pool.disconnect()
            logger.info("[RedisClient] Redis client closed")
        except Exception as e:
            logger.error(f"[RedisClient] Failed to close connection: {e}")
