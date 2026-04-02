"""
Binance REST客户端 - 基于ccxt封装
"""

import asyncio
from decimal import Decimal
from typing import Dict, Any, List, Optional
from datetime import datetime
import ccxt.async_support as ccxt
from loguru import logger

from ..config import get_settings
from .precision import PrecisionHandler


class BinanceClient:
    """Binance REST API客户端"""

    def __init__(self):
        self.settings = get_settings()
        self.exchange: Optional[ccxt.binance] = None
        self.precision = PrecisionHandler()
        self._initialized = False

    async def initialize(self):
        """初始化交易所连接"""
        if self._initialized:
            return

        config = {
            "apiKey": self.settings.BINANCE_API_KEY,
            "secret": self.settings.BINANCE_API_SECRET,
            "enableRateLimit": True,
            "timeout": 30000,
            "options": {
                "defaultType": "spot",
                "adjustForTimeDifference": True,
            },
        }

        # 添加代理支持
        if self.settings.PROXY:
            config["aiohttp_proxy"] = self.settings.PROXY
            logger.info(f"Using proxy: {self.settings.PROXY}")

        self.exchange = ccxt.binance(config)

        # 加载市场信息
        await self.exchange.load_markets()

        # 加载精度信息
        symbol = self.settings.SYMBOL
        if symbol in self.exchange.markets:
            market_info = self.exchange.markets[symbol]
            if "info" in market_info:
                self.precision.load_from_exchange_info(market_info["info"])

        self._initialized = True
        logger.info("Binance client initialized")

    async def close(self):
        """关闭连接"""
        if self.exchange:
            await self.exchange.close()
            self._initialized = False

    async def get_ticker(self) -> Dict[str, Any]:
        """获取当前行情"""
        ticker = await self.exchange.fetch_ticker(self.settings.SYMBOL)
        return {
            "symbol": ticker["symbol"],
            "last": Decimal(str(ticker["last"])),
            "bid": Decimal(str(ticker["bid"])),
            "ask": Decimal(str(ticker["ask"])),
            "high": Decimal(str(ticker["high"])),
            "low": Decimal(str(ticker["low"])),
            "volume": Decimal(str(ticker["baseVolume"])),
            "timestamp": ticker["timestamp"],
        }

    async def get_balance(self) -> Dict[str, Dict[str, Decimal]]:
        """获取账户余额"""
        balance = await self.exchange.fetch_balance()

        result = {}
        for asset in ["BTC", "USDT"]:
            if asset in balance:
                result[asset] = {
                    "free": Decimal(str(balance[asset]["free"])),
                    "used": Decimal(str(balance[asset]["used"])),
                    "total": Decimal(str(balance[asset]["total"])),
                }
            else:
                result[asset] = {
                    "free": Decimal("0"),
                    "used": Decimal("0"),
                    "total": Decimal("0"),
                }

        return result

    async def create_limit_order(
        self,
        side: str,
        price: Decimal,
        quantity: Decimal,
        client_order_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        创建限价单
        """
        # 精度处理
        price = self.precision.round_price(price)
        quantity = self.precision.round_quantity(quantity)

        # 校验
        valid, error = self.precision.validate_order(price, quantity)
        if not valid:
            raise ValueError(f"Order validation failed: {error}")

        params = {}
        if client_order_id:
            params["newClientOrderId"] = client_order_id

        try:
            order = await self.exchange.create_limit_order(
                symbol=self.settings.SYMBOL,
                side=side.lower(),
                amount=float(quantity),
                price=float(price),
                params=params,
            )

            logger.info(
                f"Order created: {side} {quantity} @ {price}, "
                f"order_id={order['id']}"
            )

            return {
                "order_id": str(order["id"]),
                "client_order_id": order.get("clientOrderId"),
                "symbol": order["symbol"],
                "side": order["side"].upper(),
                "price": Decimal(str(order["price"])),
                "quantity": Decimal(str(order["amount"])),
                "filled": Decimal(str(order.get("filled", 0))),
                "status": order["status"].upper(),
                "timestamp": order["timestamp"],
            }

        except ccxt.InsufficientFunds as e:
            logger.error(f"Insufficient funds: {e}")
            raise
        except ccxt.InvalidOrder as e:
            logger.error(f"Invalid order: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to create order: {e}")
            raise

    async def cancel_order(self, order_id: str) -> bool:
        """撤销订单"""
        try:
            await self.exchange.cancel_order(order_id, self.settings.SYMBOL)
            logger.info(f"Order canceled: {order_id}")
            return True
        except ccxt.OrderNotFound:
            logger.warning(f"Order not found: {order_id}")
            return False
        except Exception as e:
            logger.error(f"Failed to cancel order {order_id}: {e}")
            raise

    async def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """查询订单状态"""
        try:
            order = await self.exchange.fetch_order(order_id, self.settings.SYMBOL)
            return {
                "order_id": str(order["id"]),
                "client_order_id": order.get("clientOrderId"),
                "symbol": order["symbol"],
                "side": order["side"].upper(),
                "price": Decimal(str(order["price"])),
                "quantity": Decimal(str(order["amount"])),
                "filled": Decimal(str(order.get("filled", 0))),
                "status": order["status"].upper(),
                "timestamp": order["timestamp"],
            }
        except ccxt.OrderNotFound:
            return None
        except Exception as e:
            logger.error(f"Failed to fetch order {order_id}: {e}")
            raise

    async def get_open_orders(self) -> List[Dict[str, Any]]:
        """获取所有挂单"""
        orders = await self.exchange.fetch_open_orders(self.settings.SYMBOL)
        return [
            {
                "order_id": str(o["id"]),
                "client_order_id": o.get("clientOrderId"),
                "symbol": o["symbol"],
                "side": o["side"].upper(),
                "price": Decimal(str(o["price"])),
                "quantity": Decimal(str(o["amount"])),
                "filled": Decimal(str(o.get("filled", 0))),
                "status": o["status"].upper(),
                "timestamp": o["timestamp"],
            }
            for o in orders
        ]

    async def get_my_trades(
        self,
        since: Optional[int] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """获取成交记录"""
        trades = await self.exchange.fetch_my_trades(
            self.settings.SYMBOL,
            since=since,
            limit=limit,
        )
        return [
            {
                "trade_id": str(t["id"]),
                "order_id": str(t["order"]),
                "symbol": t["symbol"],
                "side": t["side"].upper(),
                "price": Decimal(str(t["price"])),
                "quantity": Decimal(str(t["amount"])),
                "cost": Decimal(str(t["cost"])),
                "fee": Decimal(str(t["fee"]["cost"])) if t.get("fee") else Decimal("0"),
                "fee_currency": t["fee"]["currency"] if t.get("fee") else "",
                "is_maker": t.get("takerOrMaker") == "maker",
                "timestamp": t["timestamp"],
            }
            for t in trades
        ]

    async def cancel_all_orders(self) -> int:
        """撤销所有挂单"""
        try:
            orders = await self.get_open_orders()
            canceled = 0
            for order in orders:
                try:
                    await self.cancel_order(order["order_id"])
                    canceled += 1
                except Exception as e:
                    logger.error(f"Failed to cancel order {order['order_id']}: {e}")
            return canceled
        except Exception as e:
            logger.error(f"Failed to cancel all orders: {e}")
            raise
