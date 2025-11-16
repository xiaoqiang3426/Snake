"""
UltimateSnakeAI - 增强调试版
版本：v3.3.0
"""
import requests
import time
import heapq
import random
from typing import List, Tuple, Optional, Dict, Set

class UltimateSnakeAI:
    def __init__(self, player_id: int, player_key: str, server_url: str = "http://localhost:8000"):
        # 初始化配置
        self.player_id = player_id
        self.player_key = player_key
        self.server_url = server_url
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "UltimateSnakeAI/3.3"})

        # 调试配置
        self.debug_mode = True
        self.last_prop_position = None
        self.emergency_count = 0
        self.last_operated_round = -1  # 跟踪已操作的回合

        # 方向系统
        self.directions = {
            1: (0, -1),   # 上
            2: (0, 1),    # 下
            3: (-1, 0),   # 左
            4: (1, 0)     # 右
        }

        # 新增初始化日志
        self._log("=========== AI 初始化 ===========")
        self._log(f"玩家ID: {player_id}")
        self._log(f"服务器: {server_url}")

    def _log(self, message: str):
        """增强调试日志"""
        if self.debug_mode:
            timestamp = time.strftime("%H:%M:%S", time.localtime())
            print(f"[{timestamp}] {message}")

    def register(self):
        """增强注册流程"""
        url = f"{self.server_url}/battle/player/register"
        payload = {
            "player_id": self.player_id,
            "player_key": self.player_key
        }
        
        try:
            resp = self.session.post(url, json=payload, timeout=3)
            data = resp.json()
            
            if data.get("success"):
                self._log("✅ 注册成功")
                return True
            elif "已存在" in data.get("message", ""):
                self._log("⚠️ 玩家已存在，继续使用")
                return True
            else:
                self._log(f"❌ 注册失败: {data.get('message')}")
                return False
        except Exception as e:
            self._log(f"‼️ 注册异常: {str(e)}")
            return False

    def get_battlefield(self) -> dict:
        """增强战场数据获取"""
        url = f"{self.server_url}/battle/player/get_battlefield"
        payload = {
            "player_id": self.player_id,
            "player_key": self.player_key
        }
        
        try:
            resp = self.session.post(url, json=payload, timeout=2)
            resp.raise_for_status()  # 检查HTTP状态码
            data = resp.json()
            
            # 兼容两种数据格式
            return data.get('data', data)  # 处理有/无data包装层的情况
        except requests.exceptions.HTTPError as http_err:
            self._log(f"‼️ HTTP错误 [{http_err.response.status_code}]")
        except Exception as e:
            self._log(f"‼️ 获取战场数据异常: {str(e)}")
        return {}

    def send_action(self, action: int):
        """增强操作日志"""
        self._log(f"--> 发送操作: {self._direction_name(action)}")
        
        url = f"{self.server_url}/battle/player/operate"
        payload = {
            "player_id": self.player_id,
            "player_key": self.player_key,
            "action": action
        }
        
        try:
            resp = self.session.post(url, json=payload, timeout=1)
            data = resp.json()
            
            if not data.get("success"):
                self._log(f"⚠️ 操作失败: {data.get('message')}")
        except Exception as e:
            self._log(f"‼️ 发送操作异常: {str(e)}")

    def _direction_name(self, direction: int) -> str:
        """方向编号转名称"""
        return {
            1: "上", 2: "下", 
            3: "左", 4: "右"
        }.get(direction, "未知")

    
    def run(self):
        """增强主循环"""
        self._log("启动主循环...")
        
        if not self.register():
            self._log("❌ 无法注册，终止运行")
            return

        last_state = ""
        while True:
            try:
                # 获取战场数据
                battlefield = self.get_battlefield()
                
                # 调试输出战场状态
                current_round = battlefield.get("round_num", 0)
                self_snake = battlefield.get("self_snake", {})
                snake_status = "存活" if self_snake.get("status") == 1 else "死亡"
                
                status_msg = (
                    f"回合: {current_round} | "
                    f"状态: {snake_status} | "
                    f"长度: {len(self_snake.get('body', []))}"
                )
                
                if status_msg != last_state:
                    self._log(status_msg)
                    last_state = status_msg

                # 存活状态处理
                if self_snake.get("status") == 1:
                    # 避免同一回合重复决策
                    if current_round != self.last_operated_round:
                        action = self.decide_move(battlefield)
                        self.send_action(action)
                        self.last_operated_round = current_round
                else:
                    self._handle_death_state(current_round)

                time.sleep(0.2)
            except KeyboardInterrupt:
                self._log("用户主动终止")
                break
            except Exception as e:
                self._log(f"‼️ 主循环异常: {str(e)}")
                time.sleep(1)

    def _handle_death_state(self, current_round: int):
        """增强死亡状态处理"""
        respawn_round = ((current_round // 200) + 1) * 200
        remaining = respawn_round - current_round
        
        debug_msg = (
            "💀 死亡中 - "
            f"复活回合: {respawn_round} | "
            f"剩余: {remaining} 回合"
        )
        
        if current_round % 50 == 0:
            self._log(debug_msg)

    def decide_move(self, battlefield: dict) -> int:
        """🆕 完整智能决策系统（带空间检查）"""
        self_snake = battlefield["self_snake"]
        head = self_snake["body"][0]
        body = self_snake["body"]
        snake_len = len(body)
        props = battlefield.get("props", [])
        opponents = battlefield.get("opponent_snakes", [])
        width = battlefield["width"]
        height = battlefield["height"]
        
        # 调试输出头部状态
        self._log(f"头部位置: ({head['x']}, {head['y']})")
        self._log(f"周围道具数: {len(props)}")
        
        # Step 1: 计算安全方向（避免碰撞）
        safe_actions = self._calculate_safe_actions(head, body, opponents, width, height)
        
        if not safe_actions:
            self._log("❌ 无安全方向！")
            return random.randint(1, 4)
        
        self._log(f"✅ 安全方向: {[self._direction_name(a) for a in safe_actions]}")
        
        # Step 2: 评估道具目标
        if props:
            best_prop = self._find_best_prop(head, props)
            if best_prop:
                target_coord = best_prop['coordinate']
                self._log(f"🎯 目标道具: 分值{best_prop['score']} 位置({target_coord['x']},{target_coord['y']})")
                
                # Step 3: 🆕 空间安全检查（长蛇≥15时）
                action = self._move_towards(head, target_coord, safe_actions)
                
                if snake_len >= 15:
                    dx, dy = self.directions[action]
                    next_pos = (head['x'] + dx, head['y'] + dy)
                    
                    # 🔧 动态调整搜索深度：长蛇用更大的深度
                    search_depth = min(15 + snake_len // 20, 25)  # 15-25步
                    open_space = self._calculate_open_space(next_pos, width, height, max_depth=search_depth)
                    
                    # 🔧 优化：动态阈值，对长蛇更宽容
                    if snake_len < 50:
                        required_space = snake_len * 1.5  # 短蛇：严格
                    elif snake_len < 100:
                        required_space = snake_len * 1.2  # 中蛇：放宽
                    else:
                        required_space = snake_len * 1.0  # 长蛇：只需大于自身长度
                    
                    # 🔧 优化：如果空间非常大（>200格），直接通过
                    if open_space < 200 and open_space < required_space:
                        self._log(f"⚠️ 空间不足！仅{open_space}格 < {required_space:.0f}格需求，切换到开阔导航")
                        # 空间不足，使用开阔空间导航
                        return self._navigate_to_open_space(safe_actions, head, width, height)
                
                self._log(f"→ 决策: {self._direction_name(action)}")
                return action
        
        # Step 4: 🆕 无目标时选择最开阔方向
        self._log(f"🔀 无目标道具，选择最开阔方向")
        return self._navigate_to_open_space(safe_actions, head, width, height)
    
    def _calculate_safe_actions(self, head: Dict, body: List, opponents: List, width: int, height: int) -> List[int]:
        """计算所有安全方向"""
        # 构建障碍物集合
        obstacles = set()
        
        # 1. 自己的身体（排除尾巴，因为下一回合会移动）
        for i, segment in enumerate(body):
            if i < len(body) - 1:  # 排除尾巴
                obstacles.add((segment['x'], segment['y']))
        
        # 2. 对手的身体
        for opp in opponents:
            if opp.get("status") == 1:  # 存活的对手
                for segment in opp.get("body", []):
                    obstacles.add((segment['x'], segment['y']))
        
        # 3. 检查每个方向
        safe_actions = []
        for action, (dx, dy) in self.directions.items():
            nx = head['x'] + dx
            ny = head['y'] + dy
            
            # 检查边界
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            
            # 检查障碍物
            if (nx, ny) in obstacles:
                continue
            
            safe_actions.append(action)
        
        # 存储障碍物供其他方法使用
        self._cached_obstacles = obstacles
        
        return safe_actions
    
    def _calculate_open_space(self, pos: Tuple[int, int], width: int, height: int, max_depth: int = 12) -> int:
        """🆕 计算某个位置周围的开阔空间（BFS）"""
        # 使用缓存的障碍物，如果没有则构建新的
        obstacles = getattr(self, '_cached_obstacles', set())
        
        if pos in obstacles:
            return 0
        
        visited = {pos}
        queue = [pos]
        depth = 0
        
        while queue and depth < max_depth:
            depth += 1
            next_queue = []
            
            for current in queue:
                for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                    nx, ny = current[0] + dx, current[1] + dy
                    next_pos = (nx, ny)
                    
                    if not (0 <= nx < width and 0 <= ny < height):
                        continue
                    
                    if next_pos in visited or next_pos in obstacles:
                        continue
                    
                    visited.add(next_pos)
                    next_queue.append(next_pos)
            
            queue = next_queue
        
        return len(visited)
    
    def _find_best_prop(self, head: Dict, props: List) -> Optional[Dict]:
        """找到最佳道具（权重 = 分值 / 距离^0.7）"""
        best_prop = None
        best_weight = 0
        
        for prop in props:
            coord = prop['coordinate']
            distance = abs(coord['x'] - head['x']) + abs(coord['y'] - head['y'])
            
            if distance == 0:
                continue
            
            weight = prop['score'] / (distance ** 0.7)
            
            if weight > best_weight:
                best_weight = weight
                best_prop = prop
        
        return best_prop
    
    def _move_towards(self, head: Dict, target: Dict, safe_actions: List[int]) -> int:
        """朝目标方向移动（选择安全且接近目标的方向）"""
        best_action = None
        best_distance = float('inf')
        
        for action in safe_actions:
            dx, dy = self.directions[action]
            nx = head['x'] + dx
            ny = head['y'] + dy
            
            # 计算移动后与目标的距离
            distance = abs(nx - target['x']) + abs(ny - target['y'])
            
            if distance < best_distance:
                best_distance = distance
                best_action = action
        
        return best_action if best_action else safe_actions[0]
    
    def _navigate_to_open_space(self, safe_actions: List[int], head: Dict, width: int, height: int) -> int:
        """🆕 开阔空间导航：选择最开阔的方向"""
        # 评估每个安全方向的开阔度
        space_scores = []
        for action in safe_actions:
            dx, dy = self.directions[action]
            next_pos = (head['x'] + dx, head['y'] + dy)
            
            # 计算这个方向的开阔空间
            open_space = self._calculate_open_space(next_pos, width, height, max_depth=15)
            space_scores.append((open_space, action))
        
        if space_scores:
            # 按开阔度排序
            space_scores.sort(reverse=True, key=lambda x: x[0])
            
            # 打印前3个最开阔的方向
            self._log(f"📊 开阔度排名:")
            for i, (space, act) in enumerate(space_scores[:3], 1):
                self._log(f"   {i}. {self._direction_name(act)}: {space}格空间")
            
            # 选择最开阔的方向
            best_space, best_action = space_scores[0]
            
            # 如果最开阔的空间太小（<20格），发出警告
            if best_space < 20:
                self._log(f"⚠️ 警告：可用空间仅{best_space}格，可能被困！")
            
            return best_action
        
        # 极端情况：连空间评估都失败了
        self._log(f"⚠️ 空间评估失败，随机选择")
        return random.choice(safe_actions) if safe_actions else random.randint(1, 4)

if __name__ == "__main__":
    ai = UltimateSnakeAI(
        player_id=3003,
        player_key="ultimate_key_3003",
        server_url="http://localhost:8000"
    )
    ai.run()
