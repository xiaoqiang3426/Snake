"""
配置加载器
"""
import json
from typing import Dict, Any

class ConfigLoader:
    """配置加载器"""
    
    @staticmethod
    def load_config(config_file: str = "config.json") -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return config
        except FileNotFoundError:
            # 返回默认配置
            return {
                "host": "0.0.0.0",
                "port": 8000,
                "map_width": 300,
                "map_height": 300,
                "round_interval_ms": 300,
                "initial_snake_length": 5,
                "death_score_loss_rate": 0.1,
                "kill_reward_rate": 0.1,
                "respawn_rounds": 200,
                "prop_refresh_interval": 200,
                "total_props": 50,
                "prop_ratio": {
                    "2": 4,
                    "4": 2,
                    "6": 2,
                    "8": 1,
                    "10": 1
                }
            }
        except json.JSONDecodeError as e:
            print(f"配置文件格式错误: {e}")
            raise

