"""
统计数据API路由
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime, date, timedelta
from decimal import Decimal
from loguru import logger

from ...models.schemas import PnLSummaryResponse, DailyStatisticsResponse, TradeResponse
from ...services.trading_service import get_trading_service

router = APIRouter()


@router.get("/summary", response_model=PnLSummaryResponse)
async def get_pnl_summary():
    """获取盈亏汇总"""
    service = await get_trading_service()

    if not service.pnl_calculator:
        return PnLSummaryResponse(
            total_buy_value=0,
            total_sell_value=0,
            total_commission=0,
            realized_pnl=0,
            unrealized_pnl=0,
            net_pnl=0,
            grid_profit=0,
            trade_count=0,
            win_rate=0,
        )

    # 计算未实现盈亏
    unrealized_pnl = Decimal("0")
    if service.grid_engine and service.current_price:
        holdings = []
        for level in service.grid_engine.grid_levels:
            if level.status in ("holding", "sell_pending") and level.filled_quantity > 0:
                holdings.append({
                    "buy_price": level.buy_price,
                    "quantity": level.filled_quantity,
                })
        unrealized_pnl = service.pnl_calculator.calculate_unrealized_pnl(
            holdings, service.current_price
        )

    summary = service.pnl_calculator.get_summary(unrealized_pnl)
    return PnLSummaryResponse(**summary)


@router.get("/daily", response_model=List[DailyStatisticsResponse])
async def get_daily_statistics(
    days: int = Query(7, ge=1, le=90, description="查询天数")
):
    """获取每日统计"""
    # TODO: 从数据库获取每日统计
    # 目前返回空列表
    return []


@router.get("/trades", response_model=List[TradeResponse])
async def get_trades(
    limit: int = Query(100, ge=1, le=1000),
):
    """获取成交记录"""
    # TODO: 从数据库获取成交记录
    return []


@router.get("/performance")
async def get_performance():
    """获取整体绩效"""
    service = await get_trading_service()

    if not service.pnl_calculator:
        return {
            "total_realized_pnl": 0,
            "total_unrealized_pnl": 0,
            "total_pnl": 0,
            "total_trades": 0,
            "completed_grids": 0,
            "avg_profit_per_grid": 0,
            "total_commission": 0,
            "net_profit_after_fees": 0,
            "roi_percent": 0,
            "daily_avg_profit": 0,
            "running_days": 0,
        }

    calc = service.pnl_calculator

    # 计算未实现盈亏
    unrealized_pnl = Decimal("0")
    if service.grid_engine and service.current_price:
        holdings = []
        for level in service.grid_engine.grid_levels:
            if level.status in ("holding", "sell_pending") and level.filled_quantity > 0:
                holdings.append({
                    "buy_price": level.buy_price,
                    "quantity": level.filled_quantity,
                })
        unrealized_pnl = calc.calculate_unrealized_pnl(holdings, service.current_price)

    # 计算运行天数
    running_days = 1
    if service.started_at:
        running_days = max(1, (datetime.now() - service.started_at).days + 1)

    total_pnl = calc.total_realized_pnl + unrealized_pnl
    daily_avg = calc.total_realized_pnl / running_days if running_days > 0 else Decimal("0")

    return {
        "total_realized_pnl": float(calc.total_realized_pnl),
        "total_unrealized_pnl": float(unrealized_pnl),
        "total_pnl": float(total_pnl),
        "total_trades": calc.completed_grids * 2,
        "completed_grids": calc.completed_grids,
        "avg_profit_per_grid": float(calc.get_avg_profit_per_grid()),
        "total_commission": float(calc.total_commission),
        "net_profit_after_fees": float(calc.total_realized_pnl),
        "roi_percent": 0,  # TODO: 计算ROI
        "daily_avg_profit": float(daily_avg),
        "running_days": running_days,
    }


@router.get("/grid-performance")
async def get_grid_performance():
    """获取各网格层级的绩效"""
    service = await get_trading_service()

    if not service.grid_engine:
        return []

    result = []
    for level in service.grid_engine.grid_levels:
        result.append({
            "level": level.level,
            "buy_price": float(level.buy_price),
            "sell_price": float(level.sell_price),
            "status": level.status,
            "filled_quantity": float(level.filled_quantity),
        })

    return result
