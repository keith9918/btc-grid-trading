"""
订单管理器 - 处理订单生命周期
"""

import asyncio
import uuid
from decimal import Decimal
from typing import Optional, Dict, List, Callable, Any
from datetime import datetime
from loguru import logger

from ..config import get_settings
from ..exchange.binance_client import BinanceClient
from .grid_engine import GridEngine


class OrderManager:
    """订单管理器"""

    def __init__(
        self,
        exchange: BinanceClient,
        grid_engine: GridEngine,
        on_order_filled: Optional[Callable] = None,
    ):
        self.settings = get_settings()
        self.exchange = exchange
        self.grid_engine = grid_engine
        self.on_order_filled = on_order_filled

        # 挂单跟踪
        self.pending_orders: Dict[str, Dict] = {}  # order_id -> order_info
        self.order_timeout = self.settings.ORDER_TIMEOUT_SECONDS

        # 超时任务
        self._timeout_tasks: Dict[str, asyncio.Task] = {}

    def generate_client_order_id(self, side: str, level: int) -> str:
        """生成客户端订单ID"""
        return f"GRID_{side}_{level}_{uuid.uuid4().hex[:8]}"

    async def place_buy_order(
        self,
        level: int,
        price: Decimal,
        quantity: Decimal,
    ) -> Optional[Dict]:
        """
        下买单
        """
        client_order_id = self.generate_client_order_id("BUY", level)

        try:
            order = await self.exchange.create_limit_order(
                side="BUY",
                price=price,
                quantity=quantity,
                client_order_id=client_order_id,
            )

            # 记录挂单
            order_info = {
                "order_id": order["order_id"],
                "client_order_id": client_order_id,
                "side": "BUY",
                "price": price,
                "quantity": quantity,
                "grid_level": level,
                "created_at": datetime.now(),
            }
            self.pending_orders[order["order_id"]] = order_info

            # 更新网格状态
            self.grid_engine.update_level_status(
                level, "buy_pending", order["order_id"]
            )

            # 启动超时监控
            self._start_timeout_monitor(order["order_id"], level)

            logger.info(f"Buy order placed: level={level}, price={price}, qty={quantity}")
            return order

        except Exception as e:
            logger.error(f"Failed to place buy order at level {level}: {e}")
            return None

    async def place_sell_order(
        self,
        level: int,
        price: Decimal,
        quantity: Decimal,
    ) -> Optional[Dict]:
        """
        下卖单
        """
        client_order_id = self.generate_client_order_id("SELL", level)

        try:
            order = await self.exchange.create_limit_order(
                side="SELL",
                price=price,
                quantity=quantity,
                client_order_id=client_order_id,
            )

            # 记录挂单
            order_info = {
                "order_id": order["order_id"],
                "client_order_id": client_order_id,
                "side": "SELL",
                "price": price,
                "quantity": quantity,
                "grid_level": level,
                "created_at": datetime.now(),
            }
            self.pending_orders[order["order_id"]] = order_info

            # 更新网格状态
            self.grid_engine.update_level_status(
                level, "sell_pending", order["order_id"]
            )

            # 启动超时监控
            self._start_timeout_monitor(order["order_id"], level)

            logger.info(f"Sell order placed: level={level}, price={price}, qty={quantity}")
            return order

        except Exception as e:
            logger.error(f"Failed to place sell order at level {level}: {e}")
            return None

    async def cancel_order(self, order_id: str) -> bool:
        """撤销订单"""
        try:
            # 取消超时任务
            if order_id in self._timeout_tasks:
                self._timeout_tasks[order_id].cancel()
                del self._timeout_tasks[order_id]

            # 撤销订单
            result = await self.exchange.cancel_order(order_id)

            # 更新本地状态
            if order_id in self.pending_orders:
                order_info = self.pending_orders[order_id]
                level = order_info["grid_level"]

                # 如果是买单被撤销，恢复层级状态
                if order_info["side"] == "BUY":
                    self.grid_engine.update_level_status(level, "empty")
                # 如果是卖单被撤销，恢复为holding状态
                elif order_info["side"] == "SELL":
                    self.grid_engine.update_level_status(level, "holding")

                del self.pending_orders[order_id]

            return result

        except Exception as e:
            logger.error(f"Failed to cancel order {order_id}: {e}")
            return False

    async def cancel_all_orders(self) -> int:
        """撤销所有挂单"""
        canceled = 0
        order_ids = list(self.pending_orders.keys())

        for order_id in order_ids:
            try:
                if await self.cancel_order(order_id):
                    canceled += 1
            except Exception as e:
                logger.error(f"Failed to cancel order {order_id}: {e}")

        return canceled

    async def handle_order_update(self, event_data: Dict):
        """
        处理订单更新事件（来自WebSocket）
        """
        order_id = event_data.get("order_id")
        status = event_data.get("status")
        side = event_data.get("side")
        filled = event_data.get("filled", Decimal("0"))

        if order_id not in self.pending_orders:
            return

        order_info = self.pending_orders[order_id]
        level = order_info["grid_level"]

        if status == "FILLED":
            # 订单完全成交
            await self._handle_order_filled(order_info, filled)

        elif status == "PARTIALLY_FILLED":
            # 部分成交
            logger.info(f"Order {order_id} partially filled: {filled}")

        elif status == "CANCELED":
            # 订单被撤销
            if order_id in self.pending_orders:
                del self.pending_orders[order_id]

            # 取消超时任务
            if order_id in self._timeout_tasks:
                self._timeout_tasks[order_id].cancel()
                del self._timeout_tasks[order_id]

    async def _handle_order_filled(self, order_info: Dict, filled_qty: Decimal):
        """处理订单成交"""
        order_id = order_info["order_id"]
        side = order_info["side"]
        level = order_info["grid_level"]
        price = order_info["price"]

        # 取消超时任务
        if order_id in self._timeout_tasks:
            self._timeout_tasks[order_id].cancel()
            del self._timeout_tasks[order_id]

        # 从挂单列表移除
        if order_id in self.pending_orders:
            del self.pending_orders[order_id]

        if side == "BUY":
            # 买单成交 -> 更新为holding状态
            self.grid_engine.on_buy_filled(level, filled_qty, order_id)

            # 回调通知
            if self.on_order_filled:
                await self.on_order_filled("BUY", level, price, filled_qty)

        elif side == "SELL":
            # 卖单成交 -> 清空层级
            self.grid_engine.on_sell_filled(level)

            # 回调通知
            if self.on_order_filled:
                await self.on_order_filled("SELL", level, price, filled_qty)

    def _start_timeout_monitor(self, order_id: str, level: int):
        """启动订单超时监控"""
        async def monitor():
            await asyncio.sleep(self.order_timeout)

            if order_id in self.pending_orders:
                logger.warning(f"Order {order_id} timeout at level {level}")
                # 可以选择撤单重挂或保持
                # await self.cancel_and_replace(order_id)

        task = asyncio.create_task(monitor())
        self._timeout_tasks[order_id] = task

    async def sync_with_exchange(self):
        """与交易所同步订单状态"""
        try:
            exchange_orders = await self.exchange.get_open_orders()
            exchange_order_ids = {o["order_id"] for o in exchange_orders}

            # 检查本地有但交易所没有的订单
            local_order_ids = set(self.pending_orders.keys())
            missing_orders = local_order_ids - exchange_order_ids

            for order_id in missing_orders:
                # 查询订单最终状态
                order = await self.exchange.get_order(order_id)
                if order:
                    if order["status"] == "FILLED":
                        order_info = self.pending_orders[order_id]
                        await self._handle_order_filled(order_info, order["filled"])
                    elif order["status"] == "CANCELED":
                        if order_id in self.pending_orders:
                            del self.pending_orders[order_id]

            logger.info(f"Order sync completed: {len(exchange_orders)} open orders")

        except Exception as e:
            logger.error(f"Failed to sync orders: {e}")

    def get_pending_orders(self) -> List[Dict]:
        """获取所有挂单"""
        return list(self.pending_orders.values())

    def get_order_by_level(self, level: int, side: str) -> Optional[Dict]:
        """获取指定层级的订单"""
        for order in self.pending_orders.values():
            if order["grid_level"] == level and order["side"] == side:
                return order
        return None
