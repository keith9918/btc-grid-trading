"""
交易控制API路由
"""

from fastapi import APIRouter, HTTPException
from decimal import Decimal
from typing import Optional
import asyncio
from loguru import logger

from ...models.schemas import (
    StartTradingRequest,
    StopTradingRequest,
    UpdateConfigRequest,
    TradingStatusResponse,
    GridLevelResponse,
    RiskStatusResponse,
)
from ...services.trading_service import get_trading_service

router = APIRouter()


@router.post("/start", response_model=TradingStatusResponse)
async def start_trading(request: StartTradingRequest):
    """启动网格交易"""
    service = await get_trading_service()

    if service.state.value == "RUNNING":
        raise HTTPException(status_code=400, detail="Trading is already running")

    try:
        # 更新配置
        if request.grid_amount_usdt:
            service.settings.GRID_AMOUNT_USDT = Decimal(str(request.grid_amount_usdt))
        if request.grid_spacing_percent:
            service.settings.GRID_SPACING_PERCENT = Decimal(str(request.grid_spacing_percent / 100))
        if request.max_levels:
            service.settings.MAX_GRID_LEVELS = request.max_levels

        # 设置锚点价格
        anchor = None
        if request.anchor_price:
            anchor = Decimal(str(request.anchor_price))

        # 启动交易
        asyncio.create_task(service.start(anchor))

        # 等待启动
        await asyncio.sleep(2)

        return TradingStatusResponse(**service.get_status())

    except Exception as e:
        logger.error(f"Failed to start trading: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop", response_model=TradingStatusResponse)
async def stop_trading(request: StopTradingRequest):
    """停止网格交易"""
    service = await get_trading_service()

    if service.state.value == "STOPPED":
        raise HTTPException(status_code=400, detail="Trading is not running")

    try:
        await service.stop(cancel_orders=request.cancel_orders)
        return TradingStatusResponse(**service.get_status())

    except Exception as e:
        logger.error(f"Failed to stop trading: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pause")
async def pause_trading():
    """暂停交易"""
    service = await get_trading_service()

    if service.state.value != "RUNNING":
        raise HTTPException(status_code=400, detail="Trading is not running")

    await service.pause()
    return {"message": "Trading paused", "state": service.state.value}


@router.post("/resume")
async def resume_trading():
    """恢复交易"""
    service = await get_trading_service()

    if service.state.value != "PAUSED":
        raise HTTPException(status_code=400, detail="Trading is not paused")

    await service.resume()
    return {"message": "Trading resumed", "state": service.state.value}


@router.get("/status", response_model=TradingStatusResponse)
async def get_trading_status():
    """获取交易状态"""
    service = await get_trading_service()
    return TradingStatusResponse(**service.get_status())


@router.get("/grid-levels")
async def get_grid_levels():
    """获取所有网格层级状态"""
    service = await get_trading_service()
    return service.get_grid_levels()


@router.get("/risk-status", response_model=RiskStatusResponse)
async def get_risk_status():
    """获取风控状态"""
    service = await get_trading_service()

    if not service.risk_controller or not service.current_price:
        return RiskStatusResponse(
            is_trading_enabled=False,
            current_levels=0,
            max_levels=service.settings.MAX_GRID_LEVELS,
            btc_ratio=0,
            max_btc_ratio=float(service.settings.MAX_BTC_RATIO),
            ratio_usage=0,
            available_levels=0,
            usdt_available=0,
        )

    risk_status = service.risk_controller.get_risk_status(service.current_price)
    return RiskStatusResponse(**risk_status)


@router.put("/config")
async def update_config(request: UpdateConfigRequest):
    """更新交易配置"""
    service = await get_trading_service()

    updated = {}

    if request.grid_amount_usdt is not None:
        service.settings.GRID_AMOUNT_USDT = Decimal(str(request.grid_amount_usdt))
        updated["grid_amount_usdt"] = request.grid_amount_usdt

    if request.grid_spacing_percent is not None:
        service.settings.GRID_SPACING_PERCENT = Decimal(str(request.grid_spacing_percent / 100))
        updated["grid_spacing_percent"] = request.grid_spacing_percent

    if request.max_levels is not None:
        service.settings.MAX_GRID_LEVELS = request.max_levels
        if service.risk_controller:
            service.risk_controller.max_levels = request.max_levels
        updated["max_levels"] = request.max_levels

    if request.max_btc_ratio is not None:
        service.settings.MAX_BTC_RATIO = Decimal(str(request.max_btc_ratio / 100))
        updated["max_btc_ratio"] = request.max_btc_ratio

    return {"message": "Config updated", "updated": updated}


@router.post("/reset-anchor")
async def reset_anchor_price(new_anchor: Optional[float] = None):
    """重置锚点价格"""
    service = await get_trading_service()

    if new_anchor:
        anchor = Decimal(str(new_anchor))
    else:
        if not service.current_price:
            raise HTTPException(status_code=400, detail="No price available")
        anchor = service.current_price

    service.anchor_price = anchor

    if service.grid_engine:
        service.grid_engine.initialize_grid(anchor)

    return {"message": "Anchor price reset", "new_anchor": float(anchor)}
