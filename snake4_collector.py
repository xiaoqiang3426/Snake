"""
蛇4 - 混合精英版（A* + 权重评估 + 主动攻击）
策略：融合蛇1的A*寻路和蛇2的智能决策
特性：
  - 蛇1贡献：A*最优路径、完整黑名单系统、对手预测
  - 蛇2贡献：动态权重评估、主动攻击、位置历史、边缘安全
  - 新增融合：智能策略切换、多目标评估
"""
import requests
import time
import heapq
import random
from typing import List, Tuple, Optional, Set, Dict

class HybridEliteSnakeAI:
    def __init__(self, player_id: int, player_key: str, server_url: str = "http://localhost:8000",
                 player_name: str = None):
        self.player_id = player_id
        self.player_key = player_key
        self.player_name = player_name
        self.server_url = server_url
        self.last_operated_round = -1
        
        # ⚡ 性能优化：Session复用
        self.session = requests.Session()
        self.session.headers.update({"Accept-Encoding": "gzip, deflate"})
        
        # 方向系统
        self.directions = {
            1: (0, -1),  # 上
            2: (0, 1),   # 下
            3: (-1, 0),  # 左
            4: (1, 0)    # 右
        }
        self.reverse_dir = {1:2, 2:1, 3:4, 4:3}
        
        # 🔥 蛇1贡献：完整黑名单系统
        self.blacklist = {
            'boundary': set(),
            'occupied': set(),
            'predicted': set(),
            'dangerous_props': set(),
            'abandoned_props': []
        }
        self.last_prop_refresh_round = 0
        
        # 🔥 蛇2贡献：位置历史（避免重复路径）
        self.position_history = []
        self.max_history_length = 20
        
        # 📊 性能监控
        self.decision_times = []
        self.max_time_samples = 10
        
        # 存活统计
        self.current_survival_rounds = 0
        self.max_survival_rounds = 0
        self.birth_round = -1
        
        # 目标追踪
        self.target_prop_pos = None
        self.stuck_counter = 0

    def register(self) -> bool:
        """注册玩家"""
        try:
            response = self.session.post(
                f"{self.server_url}/battle/player/register",
                json={"player_id": self.player_id, "player_key": self.player_key},
                timeout=5
            )
            data = response.json()
            
            if data.get("success", False):
                return True
            
            message = data.get("message", "")
            if "已存在" in message:
                print("   （玩家已存在，继续使用）")
                return True
            
            return False
        except Exception as e:
            print(f"   注册异常: {e}")
            return False

    def get_battlefield(self) -> dict:
        """获取战场信息"""
        try:
            response = self.session.post(
                f"{self.server_url}/battle/player/get_battlefield",
                json={"player_id": self.player_id, "player_key": self.player_key},
                timeout=2
            )
            
            if response.status_code != 200:
                return {}
            
            result = response.json()
            
            # 兼容两种格式
            if 'data' in result:
                return result.get('data', {})
            elif 'round_num' in result:
                return result
            else:
                return {}
        except Exception:
            return {}

    def operate(self, action: int) -> bool:
        """发送操作"""
        try:
            response = self.session.post(
                f"{self.server_url}/battle/player/operate",
                json={
                    "player_id": self.player_id,
                    "player_key": self.player_key,
                    "action": action
                },
                timeout=1
            )
            data = response.json()
            return data.get("success", False)
        except Exception:
            return False

    def init_boundary_blacklist(self, width: int, height: int):
        """🔥 蛇1贡献：初始化边界黑名单"""
        self.blacklist['boundary'].clear()
        
        for x in range(-1, width + 1):
            self.blacklist['boundary'].add((x, -1))
            self.blacklist['boundary'].add((x, height))
        for y in range(-1, height + 1):
            self.blacklist['boundary'].add((-1, y))
            self.blacklist['boundary'].add((width, y))
        
        print(f"🗺️ 地图边界已初始化: {width}x{height}，黑名单{len(self.blacklist['boundary'])}个位置")

    def update_blacklist(self, battlefield: dict):
        """🔥 蛇1贡献：更新黑名单"""
        self.blacklist['occupied'].clear()
        self.blacklist['predicted'].clear()
        self.blacklist['dangerous_props'].clear()
        
        current_round = battlefield.get('round_num', 0)
        my_snake = battlefield.get('self_snake', {})
        opponents = battlefield.get('opponent_snakes', [])
        
        # 检测道具刷新
        if current_round % 200 == 0 and current_round != self.last_prop_refresh_round:
            self.blacklist['abandoned_props'].clear()
            self.last_prop_refresh_round = current_round
        
        # 自己的身体（排除尾巴）
        my_body_count = 0
        if my_snake.get('body'):
            for i, segment in enumerate(my_snake['body']):
                if i < len(my_snake['body']) - 1:
                    self.blacklist['occupied'].add((segment['x'], segment['y']))
                    my_body_count += 1
        
        # 对手身体和预测
        opp_count = 0
        predicted_count = 0
        for opp in opponents:
            if opp.get('status') == 1 and opp.get('body'):
                opp_count += 1
                # 对手身体
                for segment in opp['body']:
                    self.blacklist['occupied'].add((segment['x'], segment['y']))
                
                # 预测对手下一步
                opp_head = opp['body'][0]
                opp_dir = opp.get('direction', 0)
                if opp_dir in self.directions:
                    dx, dy = self.directions[opp_dir]
                    predicted_pos = (opp_head['x'] + dx, opp_head['y'] + dy)
                    self.blacklist['predicted'].add(predicted_pos)
                    predicted_count += 1
        
        # 调试：仅在首次决策时显示
        if current_round == self.birth_round:
            print(f"   🛡️ 黑名单: 边界{len(self.blacklist['boundary'])} 身体{my_body_count} 对手{opp_count} 预测{predicted_count}")

    def evaluate_props_with_weight(self, head: Dict, props: List, snake_len: int) -> List:
        """🔥 蛇2贡献：动态权重评估"""
        # 动态衰减系数
        if snake_len < 20:
            decay = 0.6  # 短蛇：激进
        elif snake_len < 100:
            decay = 0.8  # 中等：平衡
        else:
            decay = 1.0  # 长蛇：保守
        
        scored_props = []
        for prop in props:
            coord = prop['coordinate']
            
            # 跳过黑名单中的道具
            if (coord['x'], coord['y']) in self.blacklist['dangerous_props']:
                continue
            
            distance = abs(coord['x'] - head['x']) + abs(coord['y'] - head['y'])
            if distance == 0:
                continue
            
            weight = prop['score'] / (distance ** decay)
            scored_props.append((weight, prop, distance))
        
        return sorted(scored_props, key=lambda x: x[0], reverse=True)

    def astar_find_path(self, start: Tuple[int, int], target: Tuple[int, int],
                        width: int, height: int) -> Optional[int]:
        """🔥 蛇1贡献：A*寻路算法"""
        # 合并所有障碍物
        obstacles = (self.blacklist['boundary'] | 
                    self.blacklist['occupied'] | 
                    self.blacklist['predicted'])
        
        def heuristic(pos: Tuple[int, int]) -> int:
            return abs(pos[0] - target[0]) + abs(pos[1] - target[1])
        
        frontier = [(heuristic(start), start, [])]
        cost_so_far = {start: 0}
        
        directions_list = [
            (0, -1, 1),  # 上
            (0, 1, 2),   # 下
            (-1, 0, 3),  # 左
            (1, 0, 4)    # 右
        ]
        
        max_iterations = 500  # 限制搜索深度
        iterations = 0
        
        while frontier and iterations < max_iterations:
            iterations += 1
            _, current, path = heapq.heappop(frontier)
            
            # 到达目标
            if current == target:
                return path[0] if path else None
            
            # 探索邻居
            for dx, dy, direction in directions_list:
                next_pos = (current[0] + dx, current[1] + dy)
                
                # 检查是否可通行
                if next_pos in obstacles:
                    continue
                if not (0 <= next_pos[0] < width and 0 <= next_pos[1] < height):
                    continue
                
                new_cost = cost_so_far[current] + 1
                
                if next_pos not in cost_so_far or new_cost < cost_so_far[next_pos]:
                    cost_so_far[next_pos] = new_cost
                    priority = new_cost + heuristic(next_pos)
                    new_path = path + [direction] if path else [direction]
                    heapq.heappush(frontier, (priority, next_pos, new_path))
        
        return None

    def check_aggressive_move(self, head: Dict, snake_len: int, opponents: List, 
                             safe_actions: List[int]) -> Optional[int]:
        """🔥 蛇2贡献：主动攻击策略"""
        if snake_len < 30:
            return None
        
        for opp in opponents:
            if opp.get('status') != 1 or not opp.get('body'):
                continue
            
            opp_len = len(opp['body'])
            if opp_len >= snake_len * 0.8:  # 只攻击明显弱者
                continue
            
            opp_head = opp['body'][0]
            distance = abs(opp_head['x'] - head['x']) + abs(opp_head['y'] - head['y'])
            
            if distance <= 3:  # 距离很近
                # 尝试朝对手头部移动
                for action in safe_actions:
                    dx, dy = self.directions[action]
                    nx, ny = head['x'] + dx, head['y'] + dy
                    new_dist = abs(nx - opp_head['x']) + abs(ny - opp_head['y'])
                    
                    if new_dist < distance:
                        print(f"   ⚔️ 主动攻击！目标长度{opp_len} 我方长度{snake_len}")
                        return action
        
        return None

    def calculate_safe_actions(self, head: Dict, body: List, opponents: List,
                              width: int, height: int) -> List[int]:
        """计算所有安全方向"""
        obstacles = (self.blacklist['boundary'] | 
                    self.blacklist['occupied'] | 
                    self.blacklist['predicted'])
        
        safe_actions = []
        for action, (dx, dy) in self.directions.items():
            nx = head['x'] + dx
            ny = head['y'] + dy
            
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            
            if (nx, ny) in obstacles:
                continue
            
            safe_actions.append(action)
        
        return safe_actions
    
    def calculate_open_space(self, pos: Tuple[int, int], width: int, height: int, max_depth: int = 10) -> int:
        """🆕 计算某个位置周围的开阔空间（BFS）"""
        obstacles = (self.blacklist['boundary'] | 
                    self.blacklist['occupied'] | 
                    self.blacklist['predicted'])
        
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

    def decide_next_move(self, battlefield: dict) -> int:
        """🔥 融合决策：结合A*和权重评估"""
        start_time = time.time()
        
        my_snake = battlefield['self_snake']
        head = my_snake['body'][0]
        body = my_snake['body']
        snake_len = len(body)
        props = battlefield.get('props', [])
        opponents = battlefield.get('opponent_snakes', [])
        width = battlefield['width']
        height = battlefield['height']
        
        # 更新黑名单
        self.update_blacklist(battlefield)
        
        # 记录位置历史
        current_pos = (head['x'], head['y'])
        self.position_history.append(current_pos)
        if len(self.position_history) > self.max_history_length:
            self.position_history.pop(0)
        
        # Step 1: 计算安全方向
        safe_actions = self.calculate_safe_actions(head, body, opponents, width, height)
        
        if not safe_actions:
            print("   ❌ 无安全方向！")
            # 调试：显示所有方向的状态
            for action, (dx, dy) in self.directions.items():
                nx, ny = head['x'] + dx, head['y'] + dy
                reason = []
                if not (0 <= nx < width and 0 <= ny < height):
                    reason.append("越界")
                if (nx, ny) in self.blacklist['boundary']:
                    reason.append("边界黑名单")
                if (nx, ny) in self.blacklist['occupied']:
                    reason.append("身体")
                if (nx, ny) in self.blacklist['predicted']:
                    reason.append("预测")
                direction_names = {1: "上", 2: "下", 3: "左", 4: "右"}
                print(f"      {direction_names[action]}({nx},{ny}): {', '.join(reason) if reason else '可用？'}")
            return random.randint(1, 4)
        
        direction_names = {1: "上", 2: "下", 3: "左", 4: "右"}
        safe_names = [direction_names[a] for a in safe_actions]
        print(f"   ✅ 安全方向: {safe_names}")
        
        # Step 2: 主动攻击检查（长蛇优先）
        if snake_len >= 30:
            aggressive_action = self.check_aggressive_move(head, snake_len, opponents, safe_actions)
            if aggressive_action:
                return aggressive_action
        
        # Step 3: 权重评估道具
        scored_props = self.evaluate_props_with_weight(head, props, snake_len)
        
        if scored_props:
            print(f"   🎯 最佳道具（前3）:")
            for i, (weight, prop, dist) in enumerate(scored_props[:3], 1):
                coord = prop['coordinate']
                print(f"      {i}. 分值{prop['score']} 距离{dist} 权重{weight:.2f} 位置({coord['x']},{coord['y']})")
            
            # 在前3个中选择距离最近的
            top_props = scored_props[:3]
            top_props_by_distance = sorted(top_props, key=lambda x: x[2])
            
            # Step 4: 使用A*寻路
            for weight, prop, dist in top_props_by_distance:
                coord = prop['coordinate']
                target_pos = (coord['x'], coord['y'])
                
                # 避免重复路径
                if target_pos in self.position_history[-5:]:
                    continue
                
                action = self.astar_find_path((head['x'], head['y']), target_pos, width, height)
                
                # 🔧 关键修复：验证A*返回的方向是否在安全方向中
                if action and action in safe_actions:
                    # 🆕 长蛇额外检查：是否会困住自己
                    if snake_len >= 15:
                        dx, dy = self.directions[action]
                        next_pos = (head['x'] + dx, head['y'] + dy)
                        
                        # 动态调整搜索深度：长蛇用更大的深度
                        search_depth = min(15 + snake_len // 20, 25)  # 15-25步
                        open_space = self.calculate_open_space(next_pos, width, height, max_depth=search_depth)
                        
                        # 🔧 优化：动态阈值，对长蛇更宽容
                        if snake_len < 50:
                            required_space = snake_len * 1.5  # 短蛇：严格
                        elif snake_len < 100:
                            required_space = snake_len * 1.2  # 中蛇：放宽
                        else:
                            required_space = snake_len * 1.0  # 长蛇：只需大于自身长度
                        
                        # 🔧 优化：如果空间非常大（>200格），直接通过
                        if open_space >= 200:
                            pass  # 绝对安全，不需要检查
                        elif open_space < required_space:
                            print(f"   ⚠️ 空间不足（{open_space}格 < {required_space:.0f}格），跳过此道具")
                            continue
                    
                    print(f"   🎯 A*寻路：目标{prop['score']}分 距离{dist} 方向{direction_names[action]}")
                    
                    # 记录决策时间
                    elapsed = (time.time() - start_time) * 1000
                    self.decision_times.append(elapsed)
                    if len(self.decision_times) > self.max_time_samples:
                        self.decision_times.pop(0)
                    
                    if elapsed > 100:
                        print(f"   ⚠️ 决策耗时: {elapsed:.1f}ms")
                    
                    return action
                elif action and action not in safe_actions:
                    # 调试：为什么这个方向不安全
                    dx, dy = self.directions[action]
                    nx, ny = head['x'] + dx, head['y'] + dy
                    print(f"   ⚠️ A*返回{direction_names[action]}({nx},{ny})不在安全方向{safe_names}中，尝试下一个目标")
                elif not action:
                    print(f"   ⚠️ A*未找到路径到({coord['x']},{coord['y']})，尝试下一个目标")
        
        # Step 5: 🆕 无有效目标，朝向最开阔的空间移动
        print(f"   🔀 无法A*寻路，选择最开阔方向")
        
        # 评估每个安全方向的开阔度
        space_scores = []
        for action in safe_actions:
            dx, dy = self.directions[action]
            next_pos = (head['x'] + dx, head['y'] + dy)
            
            # 计算这个方向的开阔空间
            open_space = self.calculate_open_space(next_pos, width, height, max_depth=15)
            space_scores.append((open_space, action, next_pos))
        
        if space_scores:
            # 按开阔度排序
            space_scores.sort(reverse=True, key=lambda x: x[0])
            
            # 打印前3个最开阔的方向
            print(f"   📊 开阔度排名:")
            for i, (space, act, pos) in enumerate(space_scores[:3], 1):
                print(f"      {i}. {direction_names[act]}: {space}格空间")
            
            # 选择最开阔的方向
            best_space, best_action, _ = space_scores[0]
            
            # 如果最开阔的空间太小（<20格），发出警告
            if best_space < 20:
                print(f"   ⚠️ 警告：可用空间仅{best_space}格，可能被困！")
            
            return best_action
        
        # 极端情况：连空间评估都失败了
        print(f"   ⚠️ 空间评估失败，随机选择")
        return random.choice(safe_actions) if safe_actions else random.randint(1, 4)

    def run(self):
        """主循环"""
        print("=" * 70)
        print("🐍 蛇4 - 混合精英版（A* + 权重评估 + 主动攻击）")
        print(f"   玩家ID: {self.player_id}")
        print(f"   服务器: {self.server_url}")
        print("   策略: A*最优路径 + 动态权重 + 主动攻击")
        print("=" * 70)
        
        if not self.register():
            print("❌ 注册失败")
            return
        
        print("✅ 注册成功\n")
        
        boundary_initialized = False
        _last_score = 0
        _last_length = 0
        
        while True:
            try:
                battlefield = self.get_battlefield()
                
                if not battlefield:
                    time.sleep(0.2)
                    continue
                
                current_round = battlefield.get('round_num', 0)
                my_snake = battlefield.get('self_snake', {})
                
                # 初始化边界
                if not boundary_initialized and battlefield.get('width'):
                    self.init_boundary_blacklist(battlefield['width'], battlefield['height'])
                    boundary_initialized = True
                
                # 检查状态
                if my_snake.get('status') != 1:
                    # 死亡状态
                    if self.birth_round > 0:
                        survival = current_round - self.birth_round
                        if survival > self.max_survival_rounds:
                            self.max_survival_rounds = survival
                        print(f"💀 死亡！存活{survival}回合（最长{self.max_survival_rounds}）")
                        self.birth_round = -1
                        self.position_history.clear()
                        self.decision_times.clear()
                    
                    time.sleep(0.5)
                    continue
                
                # 存活状态
                body = my_snake.get('body', [])
                if not body:
                    time.sleep(0.2)
                    continue
                
                snake_len = len(body)
                score = my_snake.get('score', 0)
                
                # 检查复活
                if self.birth_round == -1:
                    self.birth_round = current_round
                    print(f"🎉 复活！回合{current_round}")
                    _last_score = score
                    _last_length = snake_len
                
                # 避免同一回合重复操作
                if current_round == self.last_operated_round:
                    time.sleep(0.1)
                    continue
                
                # 决策
                print(f"\n🔍 回合{current_round} | 长度{snake_len} | 分数{score:.1f}")
                action = self.decide_next_move(battlefield)
                
                # 发送操作
                if self.operate(action):
                    self.last_operated_round = current_round
                    
                    # 检查得分
                    if score > _last_score:
                        print(f"   🎉 得分：{_last_score:.1f} → {score:.1f} (+{score - _last_score:.1f})")
                        _last_score = score
                    
                    # 检查成长
                    if snake_len > _last_length:
                        print(f"   📏 成长：{_last_length} → {snake_len}")
                        _last_length = snake_len
                    
                    # 定期报告
                    if current_round % 100 == 0:
                        survival = current_round - self.birth_round
                        avg_time = sum(self.decision_times) / len(self.decision_times) if self.decision_times else 0
                        print(f"   📊 存活{survival}回合 | 最长{self.max_survival_rounds} | 平均决策{avg_time:.1f}ms")
                
                time.sleep(0.2)
                
            except KeyboardInterrupt:
                print("\n👋 用户终止")
                break
            except Exception as e:
                print(f"❌ 异常: {e}")
                time.sleep(1)

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="蛇4 - 混合精英版")
    parser.add_argument("player_id", type=int, nargs='?', default=3004, help="玩家ID（默认3004）")
    parser.add_argument("--server", type=str, default="http://localhost:8000", help="服务器地址")
    
    args = parser.parse_args()
    
    ai = HybridEliteSnakeAI(
        player_id=args.player_id,
        player_key=f"hybrid_key_{args.player_id}",
        server_url=args.server
    )
    
    ai.run()

