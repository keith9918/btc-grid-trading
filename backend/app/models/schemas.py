"""
Pydantic数据模型
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELED = "CANCELED"


class TradingState(str, Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPING = "STOPPING"
    ERROR = "ERROR"


class GridLevelStatus(str, Enum):
    EMPTY = "empty"
    BUY_PENDING = "buy_pending"
    HOLDING = "holding"
    SELL_PENDING = "sell_pending"


# ==================== 请求模型 ====================

class StartTradingRequest(BaseModel):
    anchor_price: Optional[float] = Field(None, description="锚点价格")
    grid_amount_usdt: Optional[float] = Field(25.0, description="每格买入金额")
    grid_spacing_percent: Optional[float] = Field(0.3, description="网格间距百分比")
    max_levels: Optional[int] = Field(12, description="最大网格层数")


class StopTradingRequest(BaseModel):
    cancel_orders: bool = Field(False, description="是否撤销所有挂单")


class UpdateConfigRequest(BaseModel):
    grid_amount_usdt: Optional[float] = None
    grid_spacing_percent: Optional[float] = None
    max_levels: Optional[int] = None
    max_btc_ratio: Optional[float] = None


# ==================== 响应模型 ====================

class TradingStatusResponse(BaseModel):
    state: str
    current_price: Optional[float] = None
    anchor_price: Optional[float] = None
    current_levels: int = 0
    max_levels: int = 12
    is_trading_enabled: bool = False
    uptime_seconds: Optional[int] = None
    started_at: Optional[datetime] = None


class GridLevelResponse(BaseModel):
    level: int
    buy_price: float
    sell_price: float
    quantity: float
    status: str
    order_id: Optional[str] = None


class OrderResponse(BaseModel):
    order_id: str
    client_order_id: Optional[str] = None
    symbol: str
    side: str
    price: float
    quantity: float
    filled_quantity: float
    status: str
    grid_level: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None


class TradeResponse(BaseModel):
    trade_id: str
    order_id: str
    side: str
    price: float
    quantity: float
    quote_quantity: float
    commission: float
    commission_asset: str
    is_maker: bool
    realized_pnl: Optional[float] = None
    grid_level: Optional[int] = None
    created_at: datetime


class PositionResponse(BaseModel):
    btc_balance: float
    btc_locked: float
    btc_total: float
    usdt_balance: float
    usdt_locked: float
    usdt_total: float
    btc_value_usdt: float
    total_value_usdt: float
    btc_ratio: float
    avg_buy_price: Optional[float] = None
    current_price: float
    unrealized_pnl: float
    unrealized_pnl_percent: float


class PnLSummaryResponse(BaseModel):
    total_buy_value: float
    total_sell_value: float
    total_commission: float
    realized_pnl: float
    unrealized_pnl: float
    net_pnl: float
    grid_profit: float
    trade_count: int
    win_rate: float


class RiskStatusResponse(BaseModel):
    is_trading_enabled: bool
    current_levels: int
    max_levels: int
    btc_ratio: float
    max_btc_ratio: float
    ratio_usage: float
    available_levels: int
    usdt_available: float


class DailyStatisticsResponse(BaseModel):
    date: str
    total_trades: int
    buy_trades: int
    sell_trades: int
    total_volume_usdt: float
    total_commission: float
    realized_pnl: float
    grid_profit: float
    net_profit: float


class HoldingResponse(BaseModel):
    grid_level: int
    buy_price: float
    quantity: float
    current_value: float
    unrealized_pnl: float
    holding_time_hours: float
