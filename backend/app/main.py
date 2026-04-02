"""
BTC Grid Trading System - FastAPI主入口
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from .config import get_settings
from .models.database import init_database, close_database
from .utils.logger import setup_logger
from .api.routes import trading_router, orders_router, positions_router, statistics_router
from .api.websocket import ws_manager
from .services.trading_service import get_trading_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    settings = get_settings()

    # 启动时初始化
    setup_logger(settings.LOG_LEVEL)
    logger.info("Starting BTC Grid Trading System...")

    # 初始化数据库
    await init_database(settings.DATABASE_URL)
    logger.info("Database initialized")

    # 延迟初始化交易服务（不在启动时连接交易所）
    logger.info("Server ready. Trading service will initialize on first use.")

    yield

    # 关闭时清理
    logger.info("Shutting down...")

    from .services.trading_service import _trading_service
    if _trading_service:
        await _trading_service.cleanup()

    await close_database()
    logger.info("Shutdown complete")


app = FastAPI(
    title="BTC Grid Trading System",
    description="日内BTC网格交易系统API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(trading_router, prefix="/api/trading", tags=["Trading"])
app.include_router(orders_router, prefix="/api/orders", tags=["Orders"])
app.include_router(positions_router, prefix="/api/positions", tags=["Positions"])
app.include_router(statistics_router, prefix="/api/statistics", tags=["Statistics"])


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket端点"""
    client_id = await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await ws_manager.handle_client_message(websocket, data)
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


@app.get("/health")
async def health_check():
    """健康检查"""
    service = await get_trading_service()
    return {
        "status": "healthy",
        "trading_state": service.state.value if service else "not_initialized",
        "ws_clients": ws_manager.get_client_count(),
    }


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "BTC Grid Trading System",
        "version": "1.0.0",
        "docs": "/docs",
    }
