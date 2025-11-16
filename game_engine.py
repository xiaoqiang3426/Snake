"""
游戏引擎 - 核心游戏逻辑
"""
from models import Snake, Prop, Coordinate, Direction, SnakeStatus, SnakeBody
from typing import List, Optional, Tuple
import random

class GameEngine:
    """游戏引擎"""
    
    def __init__(self, map_width: int, map_height: int):
        self.map_width = map_width
        self.map_height = map_height
    
    def move_snake(self, snake: Snake) -> None:
        """移动蛇"""
        if snake.status != SnakeStatus.ALIVE or not snake.body:
            return
        
        # 获取当前头部位置
        head = snake.body[0]
        
        # 根据方向计算新头部位置
        new_head = SnakeBody(x=head.x, y=head.y)
        
        if snake.direction == Direction.UP:
            new_head.y -= 1
        elif snake.direction == Direction.DOWN:
            new_head.y += 1
        elif snake.direction == Direction.LEFT:
            new_head.x -= 1
        elif snake.direction == Direction.RIGHT:
            new_head.x += 1
        
        # 添加新头部
        snake.body.insert(0, new_head)
        
        # 移除尾部（默认不吃道具的情况）
        snake.body.pop()
    
    def check_collision(self, snake: Snake, all_snakes: List[Snake]) -> bool:
        """检查碰撞"""
        if snake.status != SnakeStatus.ALIVE or not snake.body:
            return False
        
        head = snake.body[0]
        
        # 检查是否撞墙
        if head.x < 0 or head.x >= self.map_width or head.y < 0 or head.y >= self.map_height:
            return True
        
        # 检查是否撞到自己的身体（跳过头部）
        for i in range(1, len(snake.body)):
            if head.x == snake.body[i].x and head.y == snake.body[i].y:
                return True
        
        # 检查是否撞到其他蛇的身体
        for other_snake in all_snakes:
            if other_snake is snake or other_snake.status != SnakeStatus.ALIVE:
                continue
            for segment in other_snake.body:
                if head.x == segment.x and head.y == segment.y:
                    return True
        
        return False
    
    def check_head_collision(self, snakes: List[Snake]) -> List[Tuple[Snake, Snake]]:
        """检查头部相撞，返回需要死亡的蛇和杀死它的蛇的元组列表"""
        collisions = []
        alive_snakes = [s for s in snakes if s.status == SnakeStatus.ALIVE and s.body]
        
        for i, snake1 in enumerate(alive_snakes):
            for snake2 in alive_snakes[i+1:]:
                head1 = snake1.body[0]
                head2 = snake2.body[0]
                
                if head1.x == head2.x and head1.y == head2.y:
                    # 头部相撞，较短的死亡
                    if len(snake1.body) < len(snake2.body):
                        collisions.append((snake1, snake2))
                    elif len(snake2.body) < len(snake1.body):
                        collisions.append((snake2, snake1))
                    # 如果长度相同，两条都死亡
                    else:
                        collisions.append((snake1, snake2))
                        collisions.append((snake2, snake1))
        
        return collisions
    
    def check_eat_prop(self, snake: Snake, props: List[Prop]) -> Optional[Prop]:
        """检查是否吃到道具"""
        if snake.status != SnakeStatus.ALIVE or not snake.body:
            return None
        
        head = snake.body[0]
        
        for prop in props:
            if head.x == prop.coordinate.x and head.y == prop.coordinate.y:
                return prop
        
        return None
    
    def grow_snake(self, snake: Snake, score_gained: int) -> None:
        """根据得分增长蛇身"""
        # 每2分增长1格
        growth = score_gained // 2
        if growth > 0 and snake.body:
            tail = snake.body[-1]
            for _ in range(growth):
                snake.body.append(SnakeBody(x=tail.x, y=tail.y))
    
    def find_safe_spawn_position(self, existing_snakes: List[Snake], safe_distance: int = 5) -> Optional[Coordinate]:
        """寻找安全的复活位置"""
        max_attempts = 100
        
        for _ in range(max_attempts):
            x = random.randint(safe_distance, self.map_width - safe_distance - 1)
            y = random.randint(safe_distance, self.map_height - safe_distance - 1)
            
            pos = Coordinate(x=x, y=y)
            
            if self._is_position_safe(pos, existing_snakes, safe_distance):
                return pos
        
        return None
    
    def find_any_free_position(self, existing_snakes: List[Snake], min_distance: int = 10) -> Optional[Coordinate]:
        """寻找任何空闲位置（确保距离边界至少 min_distance）"""
        occupied = set()
        for snake in existing_snakes:
            if snake.status == SnakeStatus.ALIVE and snake.body:
                for segment in snake.body:
                    occupied.add((segment.x, segment.y))
        
        # 尝试找一个不被占用的位置
        max_attempts = 100
        for _ in range(max_attempts):
            x = random.randint(min_distance, self.map_width - min_distance - 1)
            y = random.randint(min_distance, self.map_height - min_distance - 1)
            if (x, y) not in occupied:
                return Coordinate(x=x, y=y)
        
        # 实在找不到就返回地图中心（但确保安全距离）
        center_x = max(min_distance, min(self.map_width // 2, self.map_width - min_distance - 1))
        center_y = max(min_distance, min(self.map_height // 2, self.map_height - min_distance - 1))
        return Coordinate(x=center_x, y=center_y)
    
    def _is_position_safe(self, pos: Coordinate, existing_snakes: List[Snake], safe_distance: int) -> bool:
        """检查位置是否安全"""
        for snake in existing_snakes:
            if snake.status != SnakeStatus.ALIVE or not snake.body:
                continue
            
            for segment in snake.body:
                distance = abs(pos.x - segment.x) + abs(pos.y - segment.y)
                if distance < safe_distance:
                    return False
        
        return True
    
    def generate_random_position(self) -> Coordinate:
        """生成随机位置"""
        return Coordinate(
            x=random.randint(0, self.map_width - 1),
            y=random.randint(0, self.map_height - 1)
        )
    
    def is_position_occupied(self, pos: Coordinate, snakes: List[Snake]) -> bool:
        """检查位置是否被占用"""
        for snake in snakes:
            if snake.status != SnakeStatus.ALIVE:
                continue
            for segment in snake.body:
                if segment.x == pos.x and segment.y == pos.y:
                    return True
        return False

