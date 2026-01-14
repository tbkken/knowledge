"""
知识图谱配置文件
"""

class Neo4jConfig:
    """Neo4j数据库配置"""
    URI = "bolt://192.168.33.10:7687"
    USER = "neo4j"
    PASSWORD = "12345678"
    DATABASE = "neo4j"  # 使用默认数据库（社区版不支持多数据库）

class GraphConfig:
    """图谱构建配置"""
    # 价格区间划分
    PRICE_RANGES = [
        {"name": "入门级", "min": 0, "max": 2000},
        {"name": "经济型", "min": 2000, "max": 4000},
        {"name": "中端", "min": 4000, "max": 6000},
        {"name": "中高端", "min": 6000, "max": 8000},
        {"name": "高端", "min": 8000, "max": 10000},
        {"name": "旗舰级", "min": 10000, "max": 999999}
    ]

    # 评分等级划分
    RATING_LEVELS = [
        {"level": "优秀", "min": 4.5, "max": 5.0},
        {"level": "良好", "min": 4.0, "max": 4.5},
        {"level": "中等", "min": 3.5, "max": 4.0},
        {"level": "一般", "min": 3.0, "max": 3.5},
        {"level": "较差", "min": 0.0, "max": 3.0}
    ]

    # 相似度计算阈值
    SIMILARITY_PRICE_THRESHOLD = 1000  # 价格差异阈值
    SIMILARITY_RATING_THRESHOLD = 0.5  # 评分差异阈值
