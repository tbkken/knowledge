"""
配置管理模块
"""
import os
import json
import yaml
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from ..models import ScenarioSchema

logger = logging.getLogger(__name__)


class Config:
    """配置管理器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径
        """
        if config_path is None:
            # 默认配置文件路径
            module_dir = Path(__file__).parent.parent
            config_path = module_dir / "config" / "config.yaml"

        self.config_path = Path(config_path)
        self.config_data = self._load_config()
        self.scenarios = self._load_scenarios()

    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                logger.info(f"Config loaded from: {self.config_path}")
                return config
            else:
                logger.warning(f"Config file not found: {self.config_path}, using defaults")
                return self._get_default_config()
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "redis": {
                "host": "192.168.33.10",
                "port": 6379,
                "password": "123456",
                "db": 0
            },
            "mysql": {
                "host": "192.168.33.10",
                "port": 3306,
                "user": "root",
                "password": "123456",
                "database": "huawei_mall"
            },
            "neo4j": {
                "uri": "bolt://192.168.33.10:7687",
                "user": "root",
                "password": "12345678",
                "database": "default"
            },
            "llm": {
                "base_url": "https://api.poe.com/v1",
                "api_key": "G7VW-c1iJ-ZhDLlvDLeSp19YnKy_75Ros2_N_6ooY6w",
                "model": "gemini-3-flash",
                "timeout": 10
            },
            "perception": {
                "confidence_threshold": 0.7,
                "fuzzy_match_threshold": 0.8,
                "max_clarification_per_session": 3,
                "max_clarification_per_slot": 2
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            }
        }

    def _load_scenarios(self) -> List[ScenarioSchema]:
        """加载场景配置"""
        scenarios = []
        scenarios_dir = self.config_path.parent / "scenarios"

        if not scenarios_dir.exists():
            logger.warning(f"Scenarios directory not found: {scenarios_dir}")
            return []

        for scenario_file in scenarios_dir.glob("*.json"):
            try:
                with open(scenario_file, 'r', encoding='utf-8') as f:
                    scenario_data = json.load(f)
                    scenario = ScenarioSchema(**scenario_data)
                    scenarios.append(scenario)
                    logger.info(f"Scenario loaded: {scenario.scenario_id}")
            except Exception as e:
                logger.error(f"Failed to load scenario {scenario_file}: {e}")

        return scenarios

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键（支持点号分隔的嵌套键）
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split('.')
        value = self.config_data

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default

            if value is None:
                return default

        return value

    def get_scenarios(self) -> List[ScenarioSchema]:
        """获取所有场景配置"""
        return self.scenarios

    def reload_scenarios(self):
        """重新加载场景配置"""
        self.scenarios = self._load_scenarios()
        logger.info("Scenarios reloaded")
