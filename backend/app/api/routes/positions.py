"""
仓位查询API路由
"""

from fastapi import APIRouter, HTTPException
from typing import List
from loguru import logger

from ...models.schemas import PositionResponse, HoldingResponse
from ...services.trading_service import get_trading_service

router = APIRouter()


@router.get("/", response_model=PositionResponse)
async def get_position():
    """获取当前仓位信息"""
    service = await get_trading_service()

    if not service.position_manager or not service.current_price:
        raise HTTPException(status_code=400, detail="Service not ready")

    # 同步最新余额
    await service.position_manager.sync_balances()

    position_info = service.position_manager.get_position_info(service.current_price)
    return PositionResponse(**position_info)


@router.get("/holdings", response_model=List[HoldingResponse])
async def get_holdings():
    """获取所有持仓明细（按网格层级）"""
    service = await get_trading_service()

    if not service.grid_engine or not service.current_price:
        return []

    holdings = []
    for level in service.grid_engine.grid_levels:
        if level.status in ("holding", "sell_pending") and level.filled_quantity > 0:
            current_value = float(level.filled_quantity * service.current_price)
            cost = float(level.filled_quantity * level.buy_price)
            unrealized_pnl = current_value - cost

            holdings.append(HoldingResponse(
                grid_level=level.level,
                buy_price=float(level.buy_price),
                quantity=float(level.filled_quantity),
                current_value=current_value,
                unrealized_pnl=unrealized_pnl,
                holding_time_hours=0,  # TODO: 计算持仓时间
            ))

    return holdings


@router.get("/balances")
async def get_balances():
    """获取账户余额"""
    service = await get_trading_service()

    if not service.position_manager:
        raise HTTPException(status_code=400, detail="Service not ready")

    await service.position_manager.sync_balances()
    pm = service.position_manager

    return [
        {
            "asset": "BTC",
            "free": float(pm.btc_balance),
            "locked": float(pm.btc_locked),
            "total": float(pm.btc_total),
        },
        {
            "asset": "USDT",
            "free": float(pm.usdt_balance),
            "locked": float(pm.usdt_locked),
            "total": float(pm.usdt_total),
        },
    ]


@router.post("/sync")
async def sync_position():
    """手动同步仓位"""
    service = await get_trading_service()

    if not service.position_manager:
        raise HTTPException(status_code=400, detail="Service not ready")

    await service.position_manager.sync_balances()
    return {"message": "Position synced successfully"}
