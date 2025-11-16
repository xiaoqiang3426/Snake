"""
FastAPI 服务器主程序
"""
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from battlefield import Battlefield
from config_loader import ConfigLoader
from models import (
    RegisterRequest, RegisterResponse,
    GetBattlefieldRequest, BattlefieldResponse,
    OperateRequest, OperateResponse
)
import logging
import uvicorn
from contextlib import asynccontextmanager

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 加载配置
config = ConfigLoader.load_config()

# 创建战场
battlefield = Battlefield(config)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动
    logger.info("正在启动游戏服务器...")
    battlefield.start()
    logger.info(f"游戏服务器已启动，监听地址: {config['host']}:{config['port']}")
    yield
    # 关闭
    logger.info("正在关闭游戏服务器...")
    battlefield.stop()

# 创建 FastAPI 应用
app = FastAPI(title="贪吃蛇战场服务器", lifespan=lifespan)

# 添加 Gzip 压缩中间件
# ⚡ 性能优化：禁用GZip压缩（导致2000ms延迟）
# app.add_middleware(GZipMiddleware, minimum_size=1000)

@app.get("/")
async def root():
    """根路径 - 返回前端页面"""
    return FileResponse("static/index.html")

@app.get("/api")
async def api_info():
    """API 信息"""
    return {
        "name": "贪吃蛇战场服务器",
        "version": "1.0.0",
        "endpoints": {
            "register": "/battle/player/register",
            "get_battlefield": "/battle/player/get_battlefield",
            "operate": "/battle/player/operate",
            "status": "/battle/status",
            "leaderboard": "/battle/leaderboard",
            "observer": "/battle/observer/battlefield"
        }
    }

@app.post("/battle/player/register")
async def register_player(request: RegisterRequest):
    """注册玩家"""
    success, message = battlefield.register_player(
        request.player_id, 
        request.player_key,
        request.player_name
    )
    return RegisterResponse(success=success, message=message)

@app.post("/battle/player/get_battlefield")
async def get_battlefield(request: GetBattlefieldRequest):
    """获取战场信息"""
    player = battlefield.get_player(request.player_id)
    
    if not player:
        raise HTTPException(status_code=404, detail="玩家未找到")
    
    if player.player_key != request.player_key:
        raise HTTPException(status_code=403, detail="玩家密钥不正确")
    
    battlefield_data = battlefield.get_battlefield_for_player(request.player_id)
    
    if not battlefield_data:
        raise HTTPException(status_code=404, detail="无法获取战场信息")
    
    return battlefield_data

@app.post("/battle/player/operate")
async def operate(request: OperateRequest):
    """玩家操作"""
    player = battlefield.get_player(request.player_id)
    
    if not player:
        return OperateResponse(success=False, message="玩家未找到", error_code=5001004)
    
    if player.player_key != request.player_key:
        return OperateResponse(success=False, message="玩家密钥不正确", error_code=5001003)
    
    success, message, error_code = battlefield.operate(request.player_id, request.action)
    return OperateResponse(success=success, message=message, error_code=error_code)

@app.get("/battle/status")
async def get_status():
    """获取战场状态"""
    return battlefield.get_status()

@app.get("/battle/leaderboard")
async def get_leaderboard():
    """获取排行榜"""
    return battlefield.get_leaderboard()

@app.get("/battle/observer/battlefield")
async def get_observer_battlefield():
    """获取观察者视角的战场信息（用于前端可视化）"""
    return battlefield.get_observer_battlefield()

# 挂载静态文件（必须在所有路由定义之后）
app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=config['host'],
        port=config['port'],
        reload=False,
        access_log=False,  # ⚡ 禁用访问日志提升性能
        log_level="warning"  # ⚡ 减少日志输出
    )

