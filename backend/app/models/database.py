"""
数据库模型和连接管理
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean,
    Numeric, ForeignKey, Index, create_engine, event
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.pool import StaticPool

Base = declarative_base()


class Order(Base):
    """订单表"""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(64), unique=True, nullable=False, index=True)
    client_order_id = Column(String(64), unique=True)
    symbol = Column(String(20), nullable=False, default="BTCUSDT")
    side = Column(String(10), nullable=False)  # BUY / SELL
    order_type = Column(String(20), nullable=False, default="LIMIT")
    price = Column(Numeric(20, 8), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    filled_quantity = Column(Numeric(20, 8), default=0)
    status = Column(String(20), nullable=False, index=True)  # PENDING/OPEN/PARTIALLY_FILLED/FILLED/CANCELED
    grid_level = Column(Integer, nullable=False, index=True)
    linked_order_id = Column(String(64))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    filled_at = Column(DateTime)

    __table_args__ = (
        Index("idx_orders_status_side", "status", "side"),
    )


class Trade(Base):
    """成交记录表"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trade_id = Column(String(64), unique=True, nullable=False, index=True)
    order_id = Column(String(64), nullable=False, index=True)
    symbol = Column(String(20), nullable=False, default="BTCUSDT")
    side = Column(String(10), nullable=False)
    price = Column(Numeric(20, 8), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    quote_quantity = Column(Numeric(20, 8), nullable=False)
    commission = Column(Numeric(20, 8), nullable=False)
    commission_asset = Column(String(10), nullable=False)
    is_maker = Column(Boolean, nullable=False)
    realized_pnl = Column(Numeric(20, 8))
    grid_level = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class GridState(Base):
    """网格状态表"""
    __tablename__ = "grid_state"

    id = Column(Integer, primary_key=True, autoincrement=True)
    anchor_price = Column(Numeric(20, 8), nullable=False)
    current_level = Column(Integer, nullable=False, default=0)
    is_running = Column(Boolean, nullable=False, default=False)
    total_buy_orders = Column(Integer, default=0)
    total_sell_orders = Column(Integer, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class PositionSnapshot(Base):
    """仓位快照表"""
    __tablename__ = "position_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    btc_balance = Column(Numeric(20, 8), nullable=False)
    usdt_balance = Column(Numeric(20, 8), nullable=False)
    btc_value_usdt = Column(Numeric(20, 8), nullable=False)
    total_value_usdt = Column(Numeric(20, 8), nullable=False)
    btc_ratio = Column(Numeric(10, 4), nullable=False)
    avg_buy_price = Column(Numeric(20, 8))
    unrealized_pnl = Column(Numeric(20, 8))
    snapshot_price = Column(Numeric(20, 8), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class DailyStatistics(Base):
    """每日统计表"""
    __tablename__ = "daily_statistics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(String(10), unique=True, nullable=False, index=True)
    total_trades = Column(Integer, default=0)
    buy_trades = Column(Integer, default=0)
    sell_trades = Column(Integer, default=0)
    total_volume_usdt = Column(Numeric(20, 8), default=0)
    total_commission = Column(Numeric(20, 8), default=0)
    realized_pnl = Column(Numeric(20, 8), default=0)
    grid_profit = Column(Numeric(20, 8), default=0)
    net_profit = Column(Numeric(20, 8), default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GridLevelHolding(Base):
    """网格层级持仓表"""
    __tablename__ = "grid_level_holdings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    grid_level = Column(Integer, nullable=False, unique=True, index=True)
    buy_price = Column(Numeric(20, 8), nullable=False)
    quantity = Column(Numeric(20, 8), nullable=False)
    buy_order_id = Column(String(64))
    sell_order_id = Column(String(64))
    status = Column(String(20), nullable=False)  # empty/buy_pending/holding/sell_pending
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# 数据库引擎和会话
_engine = None
_async_session_maker = None


async def init_database(database_url: str):
    """初始化数据库"""
    global _engine, _async_session_maker

    _engine = create_async_engine(
        database_url,
        echo=False,
        pool_pre_ping=True,
    )

    _async_session_maker = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    """获取数据库会话"""
    if _async_session_maker is None:
        raise RuntimeError("Database not initialized")
    async with _async_session_maker() as session:
        yield session


async def close_database():
    """关闭数据库连接"""
    global _engine
    if _engine:
        await _engine.dispose()
