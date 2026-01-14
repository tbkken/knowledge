"""
MySQL客户端 - 用于用户画像查询
"""
import logging
from typing import Optional
import pymysql
from pymysql.cursors import DictCursor
from ..models import UserProfile, UserPreferences, PriceRange

logger = logging.getLogger(__name__)


class MySQLClient:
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
        logger.info(f"MySQL client initialized: {host}:{port}/{database}")

    def _get_connection(self):
        """获取数据库连接"""
        return pymysql.connect(**self.config)

    def load_user_profile(self, user_id: str) -> Optional[UserProfile]:
        """
        加载用户画像

        Args:
            user_id: 用户ID

        Returns:
            UserProfile对象，不存在则返回默认画像
        """
        try:
            logger.info(f"[MySQLClient] Loading user profile - user_id={user_id}")
            conn = self._get_connection()
            with conn.cursor() as cursor:
                # 查询用户基本信息
                logger.debug(f"[MySQLClient] Querying user basic info")
                sql = """
                    SELECT
                        user_id,
                        vip_level,
                        age_group,
                        location,
                        gender
                    FROM users
                    WHERE user_id = %s
                """
                cursor.execute(sql, (user_id,))
                user_data = cursor.fetchone()

                if not user_data:
                    logger.warning(f"[MySQLClient] User not found, using default profile - user_id={user_id}")
                    return UserProfile.get_default_profile(user_id)

                logger.debug(f"[MySQLClient] User basic info found - vip_level={user_data['vip_level']}, location={user_data['location']}")

                # 查询用户偏好
                logger.debug(f"[MySQLClient] Querying user preferences")
                sql = """
                    SELECT
                        preference_key,
                        preference_value
                    FROM user_preferences
                    WHERE user_id = %s
                """
                cursor.execute(sql, (user_id,))
                preferences_data = cursor.fetchall()
                logger.debug(f"[MySQLClient] Found {len(preferences_data)} preferences")

                # 构建用户画像
                preferences_dict = {row["preference_key"]: row["preference_value"] for row in preferences_data}

                # 解析偏好平台
                default_platforms = preferences_dict.get("default_platforms", "JD,TMALL,PDD").split(",")

                # 解析价格区间
                price_min = float(preferences_dict.get("price_min", 0))
                price_max = float(preferences_dict.get("price_max", 100000))

                # 解析偏好品牌
                favorite_brands = preferences_dict.get("favorite_brands", "").split(",")
                favorite_brands = [b.strip() for b in favorite_brands if b.strip()]

                # 解析兴趣标签
                interests = preferences_dict.get("interests", "").split(",")
                interests = [i.strip() for i in interests if i.strip()]

                profile = UserProfile(
                    user_id=user_id,
                    preferences=UserPreferences(
                        default_platforms=default_platforms,
                        price_range=PriceRange(min=price_min, max=price_max),
                        favorite_brands=favorite_brands
                    ),
                    interests=interests,
                    demographics={
                        "age_group": user_data.get("age_group"),
                        "location": user_data.get("location"),
                        "gender": user_data.get("gender")
                    },
                    vip_level=user_data.get("vip_level", 0)
                )

                logger.debug(f"User profile loaded: {user_id}")
                return profile

        except Exception as e:
            logger.error(f"Failed to load user profile: {e}")
            return UserProfile.get_default_profile(user_id)

    def test_connection(self) -> bool:
        """测试数据库连接"""
        try:
            conn = self._get_connection()
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                return result is not None
        except Exception as e:
            logger.error(f"MySQL connection test failed: {e}")
            return False
