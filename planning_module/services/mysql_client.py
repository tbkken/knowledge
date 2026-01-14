"""
MySQL客户端 - 用于MCP工具和Agent元数据存储
"""
import logging
import json
from typing import List, Optional, Dict, Any
import pymysql
from pymysql.cursors import DictCursor

from ..models import MCPToolMetadata, A2AAgentMetadata, MCPSourceType, MCPConfig, MCPSLA, A2AConfig, A2AExecutionConfig, A2ASLA

logger = logging.getLogger(__name__)


class PlanningMySQLClient:
    """MySQL客户端封装"""

    def __init__(
        self,
        host: str = "192.168.33.10",
        port: int = 3306,
        user: str = "root",
        password: str = "123456",
        database: str = "huawei_mall"
    ):
        """
        初始化MySQL客户端

        Args:
            host: MySQL主机地址
            port: MySQL端口
            user: 用户名
            password: 密码
            database: 数据库名
        """
        self.config = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": "utf8mb4",
            "cursorclass": DictCursor
        }
        logger.info(f"[MySQLClient] MySQL client initialized: {host}:{port}/{database}")

    def _get_connection(self):
        """获取数据库连接"""
        return pymysql.connect(**self.config)

    # ==================== MCP工具相关 ====================

    def get_mcp_tool(self, tool_id: str) -> Optional[MCPToolMetadata]:
        """
        获取MCP工具元数据

        Args:
            tool_id: 工具ID

        Returns:
            MCP工具元数据
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "SELECT * FROM mcp_tools WHERE tool_id = %s AND enabled = 1"
                cursor.execute(sql, (tool_id,))
                row = cursor.fetchone()
                if row:
                    return self._row_to_mcp_tool(row)
            return None
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to get MCP tool - tool_id={tool_id}, error={e}", exc_info=True)
            return None
        finally:
            if conn:
                conn.close()

    def get_mcp_tools_by_ids(self, tool_ids: List[str]) -> List[MCPToolMetadata]:
        """
        批量获取MCP工具元数据

        Args:
            tool_ids: 工具ID列表

        Returns:
            MCP工具元数据列表
        """
        if not tool_ids:
            return []

        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                placeholders = ','.join(['%s'] * len(tool_ids))
                sql = f"SELECT * FROM mcp_tools WHERE tool_id IN ({placeholders}) AND enabled = 1"
                cursor.execute(sql, tool_ids)
                rows = cursor.fetchall()
                return [self._row_to_mcp_tool(row) for row in rows]
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to get MCP tools by ids - error={e}", exc_info=True)
            return []
        finally:
            if conn:
                conn.close()

    def search_mcp_tools_by_category(self, category: str) -> List[MCPToolMetadata]:
        """
        按分类搜索MCP工具

        Args:
            category: 分类

        Returns:
            MCP工具元数据列表
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "SELECT * FROM mcp_tools WHERE category = %s AND enabled = 1"
                cursor.execute(sql, (category,))
                rows = cursor.fetchall()
                return [self._row_to_mcp_tool(row) for row in rows]
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to search MCP tools by category - category={category}, error={e}", exc_info=True)
            return []
        finally:
            if conn:
                conn.close()

    def search_mcp_tools_by_tags(self, tags: List[str]) -> List[MCPToolMetadata]:
        """
        按标签搜索MCP工具

        Args:
            tags: 标签列表

        Returns:
            MCP工具元数据列表
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                # 使用JSON_OVERLAPS检查标签交集
                tag_json = json.dumps(tags)
                sql = "SELECT * FROM mcp_tools WHERE JSON_OVERLAPS(tags, %s) AND enabled = 1"
                cursor.execute(sql, (tag_json,))
                rows = cursor.fetchall()
                return [self._row_to_mcp_tool(row) for row in rows]
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to search MCP tools by tags - tags={tags}, error={e}", exc_info=True)
            return []
        finally:
            if conn:
                conn.close()

    def get_all_mcp_tools(self, limit: int = 1000) -> List[MCPToolMetadata]:
        """
        获取所有启用的MCP工具

        Args:
            limit: 最大返回数量

        Returns:
            MCP工具元数据列表
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "SELECT * FROM mcp_tools WHERE enabled = 1 LIMIT %s"
                cursor.execute(sql, (limit,))
                rows = cursor.fetchall()
                return [self._row_to_mcp_tool(row) for row in rows]
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to get all MCP tools - error={e}", exc_info=True)
            return []
        finally:
            if conn:
                conn.close()

    def update_mcp_tool_stats(self, tool_id: str, success_rate: float) -> bool:
        """
        更新MCP工具统计信息

        Args:
            tool_id: 工具ID
            success_rate: 成功率

        Returns:
            是否更新成功
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "UPDATE mcp_tools SET success_rate = %s, updated_at = NOW() WHERE tool_id = %s"
                cursor.execute(sql, (success_rate, tool_id))
            conn.commit()
            logger.info(f"[MySQLClient] MCP tool stats updated - tool_id={tool_id}, success_rate={success_rate}")
            return True
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to update MCP tool stats - tool_id={tool_id}, error={e}", exc_info=True)
            return False
        finally:
            if conn:
                conn.close()

    def _row_to_mcp_tool(self, row: Dict[str, Any]) -> MCPToolMetadata:
        """将数据库行转换为MCPToolMetadata"""
        mcp_config_data = json.loads(row['mcp_config']) if isinstance(row['mcp_config'], str) else row['mcp_config']
        return MCPToolMetadata(
            tool_id=row['tool_id'],
            tool_name=row['tool_name'],
            tool_type=row.get('tool_type', 'mcp'),
            source_type=MCPSourceType(row['source_type']),
            description=row.get('description', ''),
            version=row.get('version', '1.0.0'),
            category=row.get('category', ''),
            tags=json.loads(row['tags']) if isinstance(row['tags'], str) else (row.get('tags') or []),
            mcp_config=MCPConfig(**mcp_config_data),
            parameters=json.loads(row['parameters']) if isinstance(row['parameters'], str) else (row.get('parameters') or []),
            response_schema=json.loads(row['response_schema']) if isinstance(row.get('response_schema'), str) else row.get('response_schema'),
            examples=json.loads(row['examples']) if isinstance(row.get('examples'), str) else (row.get('examples') or []),
            sla=MCPSLA(
                avg_latency_ms=row.get('sla_avg_latency_ms', 200),
                p95_latency_ms=row.get('sla_p95_latency_ms', 500),
                availability=float(row.get('sla_availability', 0.999))
            ),
            success_rate=float(row.get('success_rate', 1.0)),
            enabled=bool(row.get('enabled', True))
        )

    # ==================== A2A Agent相关 ====================

    def get_agent(self, agent_id: str) -> Optional[A2AAgentMetadata]:
        """
        获取Agent元数据

        Args:
            agent_id: Agent ID

        Returns:
            Agent元数据
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "SELECT * FROM a2a_agents WHERE agent_id = %s AND enabled = 1"
                cursor.execute(sql, (agent_id,))
                row = cursor.fetchone()
                if row:
                    return self._row_to_agent(row)
            return None
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to get agent - agent_id={agent_id}, error={e}", exc_info=True)
            return None
        finally:
            if conn:
                conn.close()

    def get_agents_by_capabilities(self, capabilities: List[str]) -> List[A2AAgentMetadata]:
        """
        按能力搜索Agent

        Args:
            capabilities: 能力列表

        Returns:
            Agent元数据列表
        """
        if not capabilities:
            return []

        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                # 查找至少有一个能力匹配的Agent
                placeholders = ','.join(['%s'] * len(capabilities))
                sql = f"""
                SELECT DISTINCT a.* FROM a2a_agents a
                JOIN agent_capabilities ac ON a.agent_id = ac.agent_id
                WHERE ac.capability IN ({placeholders}) AND a.enabled = 1
                """
                cursor.execute(sql, capabilities)
                rows = cursor.fetchall()
                return [self._row_to_agent(row) for row in rows]
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to get agents by capabilities - capabilities={capabilities}, error={e}", exc_info=True)
            return []
        finally:
            if conn:
                conn.close()

    def get_all_agents(self, limit: int = 100) -> List[A2AAgentMetadata]:
        """
        获取所有启用的Agent

        Args:
            limit: 最大返回数量

        Returns:
            Agent元数据列表
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "SELECT * FROM a2a_agents WHERE enabled = 1 LIMIT %s"
                cursor.execute(sql, (limit,))
                rows = cursor.fetchall()
                return [self._row_to_agent(row) for row in rows]
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to get all agents - error={e}", exc_info=True)
            return []
        finally:
            if conn:
                conn.close()

    def update_agent_load(self, agent_id: str, current_load: float) -> bool:
        """
        更新Agent负载

        Args:
            agent_id: Agent ID
            current_load: 当前负载

        Returns:
            是否更新成功
        """
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                sql = "UPDATE a2a_agents SET current_load = %s, updated_at = NOW() WHERE agent_id = %s"
                cursor.execute(sql, (current_load, agent_id))
            conn.commit()
            logger.info(f"[MySQLClient] Agent load updated - agent_id={agent_id}, current_load={current_load}")
            return True
        except Exception as e:
            logger.error(f"[MySQLClient] Failed to update agent load - agent_id={agent_id}, error={e}", exc_info=True)
            return False
        finally:
            if conn:
                conn.close()

    def _row_to_agent(self, row: Dict[str, Any]) -> A2AAgentMetadata:
        """将数据库行转换为A2AAgentMetadata"""
        a2a_config_data = json.loads(row['a2a_config']) if isinstance(row['a2a_config'], str) else row['a2a_config']
        execution_config_data = json.loads(row['execution_config']) if isinstance(row.get('execution_config'), str) else row.get('execution_config', {})

        return A2AAgentMetadata(
            agent_id=row['agent_id'],
            agent_name=row['agent_name'],
            agent_type=row['agent_type'],
            protocol=row.get('protocol', 'a2a'),
            description=row.get('description', ''),
            version=row.get('version', '1.0.0'),
            category=row.get('category', ''),
            tags=json.loads(row['tags']) if isinstance(row['tags'], str) else (row.get('tags') or []),
            capabilities=json.loads(row['capabilities']) if isinstance(row['capabilities'], str) else (row.get('capabilities') or []),
            a2a_config=A2AConfig(**a2a_config_data),
            input_schema=json.loads(row['input_schema']) if isinstance(row.get('input_schema'), str) else row.get('input_schema'),
            output_schema=json.loads(row['output_schema']) if isinstance(row.get('output_schema'), str) else row.get('output_schema'),
            execution_config=A2AExecutionConfig(**execution_config_data) if execution_config_data else A2AExecutionConfig(),
            sla=A2ASLA(
                avg_latency_ms=row.get('sla_avg_latency_ms', 2000),
                p95_latency_ms=row.get('sla_p95_latency_ms', 5000),
                availability=float(row.get('sla_availability', 0.99))
            ),
            current_load=float(row.get('current_load', 0.0)),
            success_rate=float(row.get('success_rate', 1.0)),
            enabled=bool(row.get('enabled', True))
        )

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            conn = self._get_connection()
            conn.ping()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"[MySQLClient] Connection test failed: {e}")
            return False
