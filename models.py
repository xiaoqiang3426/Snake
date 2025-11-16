"""
数据模型定义
"""
from pydantic import BaseModel
from typing import List, Optional
from enum import IntEnum

class Direction(IntEnum):
    """方向枚举"""
    NONE = 0
    UP = 1
    DOWN = 2
    LEFT = 3
    RIGHT = 4

class SnakeStatus(IntEnum):
    """贪吃蛇状态"""
    DEAD = 0
    ALIVE = 1

class Coordinate(BaseModel):
    """坐标"""
    x: int
    y: int

class Prop(BaseModel):
    """道具"""
    coordinate: Coordinate
    score: int

class SnakeBody(BaseModel):
    """蛇身体节点"""
    x: int
    y: int

class Snake(BaseModel):
    """贪吃蛇"""
    status: SnakeStatus = SnakeStatus.ALIVE
    direction: Direction = Direction.RIGHT
    body: List[SnakeBody] = []
    score: float = 0.0
    is_paused: bool = False
    death_round: int = 0
    
    def respawn(self, position: Coordinate, length: int):
        """复活（身体向左延伸，避免超出边界）"""
        self.status = SnakeStatus.ALIVE
        self.direction = Direction.RIGHT
        # 身体从头部向左延伸：head(x, y), body(x-1, y), ..., tail(x-4, y)
        self.body = [SnakeBody(x=position.x - i, y=position.y) for i in range(length)]
        self.is_paused = False

class Player(BaseModel):
    """玩家"""
    player_id: int
    player_key: str
    player_name: Optional[str] = None  # 玩家名称
    snake: Optional[Snake] = None
    max_length: int = 5  # 历史最长身体长度

# API 请求/响应模型
class RegisterRequest(BaseModel):
    """注册请求"""
    player_id: int
    player_key: str
    player_name: Optional[str] = None  # 玩家名称（可选，支持英文）

class RegisterResponse(BaseModel):
    """注册响应"""
    success: bool
    message: str

class GetBattlefieldRequest(BaseModel):
    """获取战场信息请求"""
    player_id: int
    player_key: str

class BattlefieldSnake(BaseModel):
    """战场中的蛇信息"""
    status: int
    direction: int
    body: List[dict]
    score: float

class BattlefieldResponse(BaseModel):
    """获取战场信息响应"""
    round_num: int
    width: int
    height: int
    self_snake: Optional[BattlefieldSnake]
    opponent_snakes: List[BattlefieldSnake]
    props: List[dict]

class OperateRequest(BaseModel):
    """操作请求"""
    player_id: int
    player_key: str
    action: int  # 1=上, 2=下, 3=左, 4=右, 5=暂停, 6=恢复

class OperateResponse(BaseModel):
    """操作响应"""
    success: bool
    message: str
    error_code: Optional[int] = None

class BattleStatus(BaseModel):
    """战场状态"""
    current_round: int
    total_players: int
    alive_players: int
    prop_count: int

class LeaderboardEntry(BaseModel):
    """排行榜条目"""
    player_id: int
    score: float
    length: int
    status: str

class ObserverBattlefieldResponse(BaseModel):
    """观察者战场信息"""
    round_num: int
    width: int
    height: int
    snakes: List[dict]
    props: List[dict]

