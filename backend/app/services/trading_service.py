"""
交易服务 - 主循环逻辑
"""

import asyncio
from decimal import Decimal
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum
from loguru import logger

from ..config import get_settings
from ..exchange.binance_client import BinanceClient
from ..exchange.binance_ws import BinanceWebSocket
from ..core.grid_engine import GridEngine
from ..core.order_manager import OrderManager
from ..core.position_manager import PositionManager
from ..core.risk_controller import RiskController
from ..core.pnl_calculator import PnLCalculator


class TradingState(str, Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPING = "STOPPING"
    ERROR = "ERROR"


class TradingService:
    """交易服务 - 主循环逻辑"""

    def __init__(self):
        self.settings = get_settings()

        # 组件
        self.exchange: Optional[BinanceClient] = None
        self.ws: Optional[BinanceWebSocket] = None
        self.grid_engine: Optional[GridEngine] = None
        self.order_manager: Optional[OrderManager] = None
        self.position_manager: Optional[PositionManager] = None
        self.risk_controller: Optional[RiskController] = None
        self.pnl_calculator: Optional[PnLCalculator] = None

        # 状态
        self.state = TradingState.STOPPED
        self.current_price: Optional[Decimal] = None
        self.anchor_price: Optional[Decimal] = None
        self.started_at: Optional[datetime] = None

        # 事件队列
        self.event_queue: asyncio.Queue = asyncio.Queue()

        # 任务
        self._tasks: set = set()

        # WebSocket广播回调
        self.ws_broadcast_callback: Optional[callable] = None

    async def initialize(self):
        """初始化所有组件"""
        logger.info("Initializing trading service...")

        # 初始化交易所客户端
        self.exchange = BinanceClient()
        await self.exchange.initialize()

        # 初始化网格引擎
        self.grid_engine = GridEngine(self.exchange.precision)

        # 初始化仓位管理器
        self.position_manager = PositionManager(self.exchange)

        # 初始化风控
        self.risk_controller = RiskController(self.position_manager)

        # 初始化订单管理器
        self.order_manager = OrderManager(
            self.exchange,
            self.grid_engine,
            on_order_filled=self._on_order_filled,
        )

        # 初始化盈亏计算器
        self.pnl_calculator = PnLCalculator()

        # 初始化WebSocket
        self.ws = BinanceWebSocket(self._handle_ws_event)

        logger.info("Trading service initialized")

    async def start(self, anchor_price: Optional[Decimal] = None):
        """启动交易服务"""
        if self.state != TradingState.STOPPED:
            logger.warning(f"Cannot start, current state: {self.state}")
            return

        self.state = TradingState.STARTING
        logger.info("Starting trading service...")

        try:
            # 同步账户余额
            await self.position_manager.sync_balances()

            # 获取当前价格
            ticker = await self.exchange.get_ticker()
            self.current_price = ticker["last"]

            # 设置锚点价格
            if anchor_price:
                self.anchor_price = anchor_price
            else:
                self.anchor_price = self.current_price

            # 初始化网格
            self.grid_engine.initialize_grid(self.anchor_price)

            # 连接WebSocket
            await self.ws.connect()
            await self.ws.subscribe_book_ticker(self.settings.SYMBOL)

            # 启动主循环
            self.state = TradingState.RUNNING
            self.started_at = datetime.now()

            # 启动后台任务
            self._tasks.add(asyncio.create_task(self._main_loop()))
            self._tasks.add(asyncio.create_task(self._event_processor()))
            self._tasks.add(asyncio.create_task(self._health_check_loop()))
            self._tasks.add(asyncio.create_task(self._position_sync_loop()))

            logger.info(
                f"Trading started: anchor={self.anchor_price}, "
                f"current={self.current_price}"
            )

        except Exception as e:
            self.state = TradingState.ERROR
            logger.error(f"Failed to start trading service: {e}")
            raise

    async def stop(self, cancel_orders: bool = False):
        """停止交易服务"""
        if self.state not in [TradingState.RUNNING, TradingState.PAUSED]:
            return

        self.state = TradingState.STOPPING
        logger.info("Stopping trading service...")

        # 停止接收新订单
        self.risk_controller.emergency_stop("Manual stop")

        # 撤销所有挂单
        if cancel_orders:
            await self.order_manager.cancel_all_orders()

        # 取消所有任务
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()

        # 断开WebSocket
        if self.ws:
            await self.ws.disconnect()

        self.state = TradingState.STOPPED
        self.started_at = None
        logger.info("Trading service stopped")

    async def pause(self):
        """暂停交易"""
        if self.state == TradingState.RUNNING:
            self.risk_controller.emergency_stop("Manual pause")
            self.state = TradingState.PAUSED
            logger.info("Trading paused")

    async def resume(self):
        """恢复交易"""
        if self.state == TradingState.PAUSED:
            self.risk_controller.resume_trading()
            self.state = TradingState.RUNNING
            logger.info("Trading resumed")

    async def _main_loop(self):
        """主循环 - 网格维护"""
        while self.state == TradingState.RUNNING:
            try:
                if self.risk_controller.is_trading_enabled:
                    # 维护买单
                    await self._maintain_buy_orders()

                    # 维护卖单
                    await self._maintain_sell_orders()

                await asyncio.sleep(1)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Main loop error: {e}")
                await asyncio.sleep(5)

    async def _maintain_buy_orders(self):
        """维护买单网格"""
        if not self.current_price:
            return

        # 获取需要挂买单的层级
        levels = self.grid_engine.get_levels_needing_buy_orders(self.current_price)

        for level in levels:
            # 风控检查
            allowed, reason = self.risk_controller.check_buy_allowed(self.current_price)
            if not allowed:
                logger.debug(f"Buy not allowed: {reason}")
                break

            # 检查是否已有挂单
            existing = self.order_manager.get_order_by_level(level.level, "BUY")
            if existing:
                continue

            # 下买单
            order = await self.order_manager.place_buy_order(
                level=level.level,
                price=level.buy_price,
                quantity=level.quantity,
            )

            if order:
                self.risk_controller.update_level_count(1)

    async def _maintain_sell_orders(self):
        """维护卖单网格"""
        # 获取需要挂卖单的层级
        levels = self.grid_engine.get_levels_needing_sell_orders()

        for level in levels:
            # 检查是否已有挂单
            existing = self.order_manager.get_order_by_level(level.level, "SELL")
            if existing:
                continue

            # 下卖单
            await self.order_manager.place_sell_order(
                level=level.level,
                price=level.sell_price,
                quantity=level.filled_quantity,
            )

    async def _event_processor(self):
        """事件处理器"""
        while self.state in [TradingState.RUNNING, TradingState.PAUSED]:
            try:
                event = await asyncio.wait_for(
                    self.event_queue.get(),
                    timeout=5.0
                )

                event_type = event.get("type")

                if event_type == "BOOK_TICKER":
                    await self._handle_book_ticker(event)
                elif event_type == "ORDER_UPDATE":
                    await self._handle_order_update(event)
                elif event_type == "ACCOUNT_UPDATE":
                    await self._handle_account_update(event)

            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Event processor error: {e}")

    async def _handle_ws_event(self, event: Dict[str, Any]):
        """WebSocket事件回调"""
        await self.event_queue.put(event)

    async def _handle_book_ticker(self, event: Dict):
        """处理行情更新"""
        data = event.get("data", {})
        bid = data.get("bid")
        ask = data.get("ask")

        if bid and ask:
            self.current_price = (bid + ask) / 2

            # 广播价格更新
            if self.ws_broadcast_callback:
                await self.ws_broadcast_callback("price", {
                    "price": float(self.current_price),
                    "bid": float(bid),
                    "ask": float(ask),
                })

    async def _handle_order_update(self, event: Dict):
        """处理订单更新"""
        data = event.get("data", {})
        await self.order_manager.handle_order_update(data)

    async def _handle_account_update(self, event: Dict):
        """处理账户更新"""
        await self.position_manager.sync_balances()

        # 广播仓位更新
        if self.ws_broadcast_callback and self.current_price:
            position_info = self.position_manager.get_position_info(self.current_price)
            await self.ws_broadcast_callback("position", position_info)

    async def _on_order_filled(
        self,
        side: str,
        level: int,
        price: Decimal,
        quantity: Decimal
    ):
        """订单成交回调"""
        if side == "BUY":
            # 买单成交，更新仓位统计
            self.position_manager.update_on_buy(price, quantity)

            # 广播
            if self.ws_broadcast_callback:
                await self.ws_broadcast_callback("trade", {
                    "side": "BUY",
                    "level": level,
                    "price": float(price),
                    "quantity": float(quantity),
                })

        elif side == "SELL":
            # 卖单成交，计算利润
            grid_level = self.grid_engine.get_level(level)
            if grid_level:
                profit_info = self.pnl_calculator.record_grid_completion(
                    grid_level.buy_price,
                    price,
                    quantity,
                )

                # 更新仓位统计
                self.position_manager.update_on_sell(quantity)

                # 更新风控层数
                self.risk_controller.update_level_count(-1)

                # 广播
                if self.ws_broadcast_callback:
                    await self.ws_broadcast_callback("trade", {
                        "side": "SELL",
                        "level": level,
                        "price": float(price),
                        "quantity": float(quantity),
                        "profit": float(profit_info["net_profit"]),
                    })

                    # 广播盈亏更新
                    summary = self.pnl_calculator.get_summary()
                    await self.ws_broadcast_callback("pnl", summary)

    async def _health_check_loop(self):
        """健康检查循环"""
        while self.state in [TradingState.RUNNING, TradingState.PAUSED]:
            try:
                # 检查WebSocket连接
                if self.ws and not self.ws.is_connected:
                    logger.warning("WebSocket disconnected, reconnecting...")
                    await self.ws.connect()
                    await self.ws.subscribe_book_ticker(self.settings.SYMBOL)

                # 订单一致性检查
                await self.order_manager.sync_with_exchange()

                await asyncio.sleep(30)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(10)

    async def _position_sync_loop(self):
        """仓位同步循环"""
        while self.state in [TradingState.RUNNING, TradingState.PAUSED]:
            try:
                await self.position_manager.sync_balances()
                await asyncio.sleep(60)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Position sync error: {e}")
                await asyncio.sleep(30)

    def get_status(self) -> Dict:
        """获取当前状态"""
        uptime = None
        if self.started_at:
            uptime = int((datetime.now() - self.started_at).total_seconds())

        return {
            "state": self.state.value,
            "current_price": float(self.current_price) if self.current_price else None,
            "anchor_price": float(self.anchor_price) if self.anchor_price else None,
            "current_levels": self.risk_controller.current_levels if self.risk_controller else 0,
            "max_levels": self.settings.MAX_GRID_LEVELS,
            "is_trading_enabled": self.risk_controller.is_trading_enabled if self.risk_controller else False,
            "uptime_seconds": uptime,
            "started_at": self.started_at.isoformat() if self.started_at else None,
        }

    def get_grid_levels(self) -> list:
        """获取网格层级"""
        if not self.grid_engine:
            return []

        return [
            {
                "level": l.level,
                "buy_price": float(l.buy_price),
                "sell_price": float(l.sell_price),
                "quantity": float(l.quantity),
                "status": l.status,
                "order_id": l.buy_order_id or l.sell_order_id,
            }
            for l in self.grid_engine.grid_levels
        ]

    async def cleanup(self):
        """清理资源"""
        if self.exchange:
            await self.exchange.close()
        if self.ws:
            await self.ws.disconnect()


# 全局单例
_trading_service: Optional[TradingService] = None


async def get_trading_service() -> TradingService:
    """获取交易服务单例"""
    global _trading_service
    if _trading_service is None:
        _trading_service = TradingService()
        await _trading_service.initialize()
    return _trading_service
