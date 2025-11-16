"""
示例客户端 - 基础机器人
"""
import requests
import time
import random

class ExampleClient:
    def __init__(self, player_id: int, player_key: str, server_url: str = "http://localhost:8000"):
        self.player_id = player_id
        self.player_key = player_key
        self.server_url = server_url
    
    def register(self) -> bool:
        """注册玩家"""
        try:
            response = requests.post(
                f"{self.server_url}/battle/player/register",
                json={"player_id": self.player_id, "player_key": self.player_key},
                timeout=5
            )
            data = response.json()
            return data.get("success", False)
        except:
            return False
    
    def get_battlefield(self) -> dict:
        """获取战场信息"""
        try:
            response = requests.post(
                f"{self.server_url}/battle/player/get_battlefield",
                json={"player_id": self.player_id, "player_key": self.player_key},
                headers={"Accept-Encoding": "gzip, deflate"},
                timeout=2
            )
            return response.json()
        except:
            return {}
    
    def operate(self, action: int) -> bool:
        """执行操作"""
        try:
            response = requests.post(
                f"{self.server_url}/battle/player/operate",
                json={"player_id": self.player_id, "player_key": self.player_key, "action": action},
                timeout=1
            )
            data = response.json()
            return data.get("success", False)
        except:
            return False
    
    def decide_next_move(self, battlefield: dict) -> int:
        """决策下一步移动 - 随机移动"""
        if 'self_snake' not in battlefield:
            return 0
        
        self_snake = battlefield['self_snake']
        if self_snake['status'] != 1:  # 已死亡
            return 0
        
        current_direction = self_snake.get('direction', 0)
        
        # 可能的方向
        directions = [1, 2, 3, 4]  # 上下左右
        
        # 过滤掉回头方向
        opposite = {1: 2, 2: 1, 3: 4, 4: 3}
        if current_direction != 0:
            opposite_dir = opposite.get(current_direction)
            if opposite_dir in directions:
                directions.remove(opposite_dir)
        
        # 随机选择一个方向
        return random.choice(directions) if directions else current_direction
    
    def run(self):
        """运行机器人"""
        print(f"\n示例机器人启动 - 玩家ID: {self.player_id}\n")
        
        # 注册
        if self.register():
            print("✅ 注册成功")
        else:
            print("❌ 注册失败")
            return
        
        # 主循环
        while True:
            try:
                # 获取战场信息
                battlefield = self.get_battlefield()
                
                if not battlefield:
                    time.sleep(0.3)
                    continue
                
                # 决策
                action = self.decide_next_move(battlefield)
                
                if action > 0:
                    self.operate(action)
                
                time.sleep(0.3)
                
            except KeyboardInterrupt:
                print("\n机器人已停止")
                break
            except Exception as e:
                print(f"错误: {e}")
                time.sleep(1)

if __name__ == "__main__":
    client = ExampleClient(player_id=9999, player_key="example_key")
    client.run()

