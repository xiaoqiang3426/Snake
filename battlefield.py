"""
战场管理
"""
from models import Player, Snake, Prop, Coordinate, Direction, SnakeStatus, SnakeBody
from game_engine import GameEngine
from typing import Dict, List, Optional
import threading
import time
import random
from datetime import datetime

class Battlefield:
    """战场"""
    
    def __init__(self, config: dict):
        self.map_width = config.get('map_width', 300)
        self.map_height = config.get('map_height', 300)
        self.round_interval_ms = config.get('round_interval_ms', 300)
        self.initial_snake_length = config.get('initial_snake_length', 5)
        self.death_score_loss_rate = config.get('death_score_loss_rate', 0.1)
        self.kill_reward_rate = config.get('kill_reward_rate', 0.1)
        self.respawn_rounds = config.get('respawn_rounds', 200)
        self.prop_refresh_interval = config.get('prop_refresh_interval', 200)
        self.total_props = config.get('total_props', 50)
        self.prop_ratio = config.get('prop_ratio', {"2": 4, "4": 2, "6": 2, "8": 1, "10": 1})
        
        self.current_round = 0
        self.players: Dict[int, Player] = {}
        self.props: List[Prop] = []
        self.engine = GameEngine(self.map_width, self.map_height)
        self.lock = threading.RLock()
        self.running = False
        self.game_thread: Optional[threading.Thread] = None
        
        # 初始化道具
        self._refresh_props()
        
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{current_time}] 战场已启动，地图大小: {self.map_width}x{self.map_height}")
        print(f"[{current_time}] 初始道具数量: {len(self.props)}")
    
    def start(self):
        """启动游戏循环"""
        if self.running:
            return
        
        self.running = True
        self.game_thread = threading.Thread(target=self._game_loop, daemon=True)
        self.game_thread.start()
    
    def stop(self):
        """停止游戏循环"""
        self.running = False
        if self.game_thread:
            self.game_thread.join(timeout=2)
    
    def _game_loop(self):
        """游戏主循环"""
        while self.running:
            start_time = time.time()
            
            with self.lock:
                self.current_round += 1
                
                # 刷新道具
                if self.current_round % self.prop_refresh_interval == 0:
                    self._refresh_props()
                
                # 移动所有存活的蛇
                alive_snakes = []
                for player in self.players.values():
                    if player.snake and player.snake.status == SnakeStatus.ALIVE and not player.snake.is_paused:
                        self.engine.move_snake(player.snake)
                        alive_snakes.append(player.snake)
                
                # 检查碰撞
                for player in self.players.values():
                    snake = player.snake
                    if not snake or snake.status != SnakeStatus.ALIVE:
                        continue
                    
                    if self.engine.check_collision(snake, alive_snakes):
                        self._handle_death(snake, None, self.current_round)
                
                # 检查头部相撞
                head_collisions = self.engine.check_head_collision(alive_snakes)
                for dead_snake, killer_snake in head_collisions:
                    self._handle_death(dead_snake, killer_snake, self.current_round)
                
                # 检查吃道具
                for player in self.players.values():
                    snake = player.snake
                    if not snake or snake.status != SnakeStatus.ALIVE:
                        continue
                    
                    eaten_prop = self.engine.check_eat_prop(snake, self.props)
                    if eaten_prop:
                        # 增加分数
                        snake.score += eaten_prop.score
                        # 增长身体
                        self.engine.grow_snake(snake, eaten_prop.score)
                        # 更新历史最长长度
                        current_length = len(snake.body)
                        if current_length > player.max_length:
                            player.max_length = current_length
                        # 移除道具
                        self.props.remove(eaten_prop)
                
                # 检查复活
                for player in self.players.values():
                    snake = player.snake
                    if not snake:
                        continue
                    
                    if (snake.status == SnakeStatus.DEAD and 
                        not snake.is_paused and
                        self.current_round - snake.death_round >= self.respawn_rounds):
                        
                        alive_snakes = [p.snake for p in self.players.values()
                                      if p.snake and p.snake.status == SnakeStatus.ALIVE]
                        
                        # 多层级寻找安全位置（确保距离边界至少有身体长度的空间）
                        min_safe_distance = self.initial_snake_length  # 至少5格，避免身体超出边界
                        spawn_pos = self.engine.find_safe_spawn_position(alive_snakes, safe_distance=max(5, min_safe_distance))
                        if not spawn_pos:
                            spawn_pos = self.engine.find_safe_spawn_position(alive_snakes, safe_distance=min_safe_distance)
                        if not spawn_pos:
                            spawn_pos = self.engine.find_any_free_position(alive_snakes, min_distance=min_safe_distance)
                        
                        if spawn_pos:
                            snake.respawn(spawn_pos, self.initial_snake_length)
                            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            print(f"[{current_time}] 回合 {self.current_round} - 玩家 {player.player_id} 复活于 头({spawn_pos.x}, {spawn_pos.y}) 尾({spawn_pos.x - self.initial_snake_length + 1}, {spawn_pos.y})")
                        else:
                            print(f"警告: 玩家 {player.player_id} 找不到复活位置！")
            
            # 控制循环速度
            elapsed = time.time() - start_time
            sleep_time = max(0, self.round_interval_ms / 1000.0 - elapsed)
            time.sleep(sleep_time)
    
    def _refresh_props(self):
        """刷新道具（动态数量）"""
        with self.lock:
            self.props.clear()
            
            # 动态计算道具数量
            player_count = len(self.players)
            if player_count <= 10:
                target_props = 50  # 不超过10名玩家时，固定50个
            else:
                target_props = player_count * 5  # 超过10名玩家时，玩家数×5
            
            # 根据比例生成道具
            prop_counts = {}
            total_ratio = sum(self.prop_ratio.values())
            for score_str, ratio in self.prop_ratio.items():
                score = int(score_str)
                count = int(target_props * ratio / total_ratio)
                prop_counts[score] = count
            
            # 确保总数正确
            actual_total = sum(prop_counts.values())
            if actual_total < target_props:
                # 补充到最高分道具
                max_score = max(prop_counts.keys())
                prop_counts[max_score] += (target_props - actual_total)
            
            # 生成道具
            occupied_positions = set()
            for player in self.players.values():
                if player.snake and player.snake.status == SnakeStatus.ALIVE:
                    for segment in player.snake.body:
                        occupied_positions.add((segment.x, segment.y))
            
            for score, count in prop_counts.items():
                for _ in range(count):
                    max_attempts = 100
                    for _ in range(max_attempts):
                        pos = self.engine.generate_random_position()
                        if (pos.x, pos.y) not in occupied_positions:
                            self.props.append(Prop(coordinate=pos, score=score))
                            occupied_positions.add((pos.x, pos.y))
                            break
            
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{current_time}] 回合 {self.current_round} - 刷新道具: 玩家数 {player_count}，生成了 {len(self.props)} 个道具（目标: {target_props}）")
    
    def _handle_death(self, snake: Snake, killer_snake: Optional[Snake], current_round: int):
        """处理死亡"""
        if snake.status == SnakeStatus.DEAD:
            return
        
        # 扣除分数
        lost_score = snake.score * self.death_score_loss_rate
        snake.score -= lost_score
        snake.score = max(0, snake.score)
        
        # 如果有杀手，奖励分数
        if killer_snake and killer_snake.status == SnakeStatus.ALIVE:
            reward = lost_score * self.kill_reward_rate
            killer_snake.score += reward
        
        # 标记为死亡
        snake.status = SnakeStatus.DEAD
        snake.death_round = current_round
        snake.body.clear()
    
    def register_player(self, player_id: int, player_key: str, player_name: str = None) -> tuple[bool, str]:
        """注册玩家"""
        with self.lock:
            if player_id in self.players:
                return False, "玩家ID已存在"
            
            # 创建新玩家
            player = Player(player_id=player_id, player_key=player_key, player_name=player_name)
            
            # 初始化蛇
            alive_snakes = [p.snake for p in self.players.values()
                          if p.snake and p.snake.status == SnakeStatus.ALIVE]
            
            spawn_pos = self.engine.find_safe_spawn_position(alive_snakes)
            if not spawn_pos:
                spawn_pos = self.engine.find_safe_spawn_position(alive_snakes, safe_distance=3)
            if not spawn_pos:
                spawn_pos = self.engine.find_safe_spawn_position(alive_snakes, safe_distance=1)
            if not spawn_pos:
                spawn_pos = self.engine.find_any_free_position(alive_snakes)
            
            if not spawn_pos:
                spawn_pos = Coordinate(x=self.map_width // 2, y=self.map_height // 2)
            
            snake = Snake(
                status=SnakeStatus.ALIVE,
                direction=Direction.RIGHT,
                body=[SnakeBody(x=spawn_pos.x + i, y=spawn_pos.y) 
                     for i in range(self.initial_snake_length)],
                score=0.0,
                is_paused=False
            )
            
            player.snake = snake
            self.players[player_id] = player
            
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{current_time}] 玩家 {player_id} 注册成功，初始位置: ({spawn_pos.x}, {spawn_pos.y})")
            
            return True, "注册成功"
    
    def get_player(self, player_id: int) -> Optional[Player]:
        """获取玩家"""
        with self.lock:
            return self.players.get(player_id)
    
    def operate(self, player_id: int, action: int) -> tuple[bool, str, Optional[int]]:
        """玩家操作"""
        with self.lock:
            player = self.players.get(player_id)
            if not player:
                return False, "玩家未找到", 5001004
            
            snake = player.snake
            if not snake:
                return False, "贪吃蛇未找到", 5001004
            
            # 操作码: 1=上, 2=下, 3=左, 4=右, 5=暂停, 6=恢复
            if action in [1, 2, 3, 4]:
                # 检查是否死亡
                if snake.status == SnakeStatus.DEAD:
                    return False, "贪吃蛇已死亡", 5001008
                
                # 检查是否回头
                opposite = {1: 2, 2: 1, 3: 4, 4: 3}
                if snake.direction != Direction.NONE and action == opposite.get(snake.direction, 0):
                    return False, "贪吃蛇不能回头", 5001006
                
                snake.direction = Direction(action)
                return True, "操作成功", None
            
            elif action == 5:  # 暂停
                if snake.status == SnakeStatus.ALIVE:
                    return False, "贪吃蛇战斗中不能暂停", 5001007
                snake.is_paused = True
                return True, "暂停成功", None
            
            elif action == 6:  # 恢复
                snake.is_paused = False
                return True, "恢复成功", None
            
            else:
                return False, "操作不正确", 5001005
    
    def get_battlefield_for_player(self, player_id: int) -> Optional[dict]:
        """获取玩家视角的战场信息"""
        with self.lock:
            player = self.players.get(player_id)
            if not player or not player.snake:
                return None
            
            # 自己的蛇
            self_snake_data = {
                "status": player.snake.status.value,
                "direction": player.snake.direction.value,
                "body": [{"x": seg.x, "y": seg.y} for seg in player.snake.body],
                "score": player.snake.score
            }
            
            # 对手的蛇
            opponent_snakes_data = []
            for pid, p in self.players.items():
                if pid != player_id and p.snake:
                    opponent_snakes_data.append({
                        "status": p.snake.status.value,
                        "direction": p.snake.direction.value,
                        "body": [{"x": seg.x, "y": seg.y} for seg in p.snake.body],
                        "score": p.snake.score
                    })
            
            # 道具
            props_data = [
                {"coordinate": {"x": prop.coordinate.x, "y": prop.coordinate.y}, "score": prop.score}
                for prop in self.props
            ]
            
            return {
                "round_num": self.current_round,
                "width": self.map_width,
                "height": self.map_height,
                "self_snake": self_snake_data,
                "opponent_snakes": opponent_snakes_data,
                "props": props_data
            }
    
    def get_observer_battlefield(self) -> dict:
        """获取观察者视角的战场信息"""
        with self.lock:
            snakes_data = []
            for player_id, player in self.players.items():
                if player.snake:
                    snakes_data.append({
                        "player_id": player_id,
                        "status": player.snake.status.value,
                        "direction": player.snake.direction.value,
                        "body": [{"x": seg.x, "y": seg.y} for seg in player.snake.body],
                        "score": player.snake.score,
                        "length": len(player.snake.body)
                    })
            
            props_data = [
                {"coordinate": {"x": prop.coordinate.x, "y": prop.coordinate.y}, "score": prop.score}
                for prop in self.props
            ]
            
            return {
                "round_num": self.current_round,
                "width": self.map_width,
                "height": self.map_height,
                "snakes": snakes_data,
                "props": props_data
            }
    
    def get_status(self) -> dict:
        """获取战场状态"""
        with self.lock:
            alive_count = sum(1 for p in self.players.values() 
                            if p.snake and p.snake.status == SnakeStatus.ALIVE)
            
            return {
                "current_round": self.current_round,
                "total_players": len(self.players),
                "alive_players": alive_count,
                "prop_count": len(self.props)
            }
    
    def get_leaderboard(self) -> List[dict]:
        """获取排行榜"""
        with self.lock:
            leaderboard = []
            for player_id, player in self.players.items():
                if player.snake:
                    status_str = "存活" if player.snake.status == SnakeStatus.ALIVE else "死亡"
                    # 使用玩家名称，如果没有则显示玩家ID
                    display_name = player.player_name if player.player_name else f"Player {player_id}"
                    leaderboard.append({
                        "player_id": player_id,
                        "player_name": display_name,
                        "score": player.snake.score,
                        "length": len(player.snake.body),
                        "max_length": player.max_length,  # 历史最长长度
                        "status": status_str
                    })
            
            # 按分数降序排列
            leaderboard.sort(key=lambda x: x["score"], reverse=True)
            return leaderboard

