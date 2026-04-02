"""
Binance WebSocket客户端 - 实时数据订阅
"""

import asyncio
import json
import time
from typing import Optional, Callable, Dict, Any, Set
from datetime import datetime
from decimal import Decimal
import aiohttp
from loguru import logger

from ..config import get_settings


class BinanceWebSocket:
    """Binance WebSocket客户端"""

    def __init__(self, event_callback: Callable[[Dict[str, Any]], None]):
        self.settings = get_settings()
        self.event_callback = event_callback

        # WebSocket连接
        self.ws_public: Optional[aiohttp.ClientWebSocketResponse] = None
        self.ws_user: Optional[aiohttp.ClientWebSocketResponse] = None
        self.session: Optional[aiohttp.ClientSession] = None

        # 连接状态
        self.is_connected: bool = False
        self.is_user_stream_connected: bool = False

        # Listen Key
        self.listen_key: Optional[str] = None

        # 重连配置
        self.reconnect_delay: int = 5
        self.max_reconnect_attempts: int = 10
        self.reconnect_attempts: int = 0

        # 任务
        self._tasks: Set[asyncio.Task] = set()
        self._running = False

    async def connect(self):
        """建立WebSocket连接"""
        logger.info("Connecting to Binance WebSocket...")

        # 配置代理
        self._proxy = None
        if self.settings.PROXY:
            self._proxy = self.settings.PROXY
            logger.info(f"WebSocket using proxy: {self.settings.PROXY}")

        self.session = aiohttp.ClientSession()
        self._running = True

        # 连接公共数据流
        await self._connect_public_stream()

        # 获取Listen Key并连接用户数据流
        await self._create_listen_key()
        await self._connect_user_stream()

        self.is_connected = True
        self.reconnect_attempts = 0

        # 启动后台任务
        self._tasks.add(asyncio.create_task(self._heartbeat_loop()))
        self._tasks.add(asyncio.create_task(self._refresh_listen_key_loop()))

        logger.info("WebSocket connected successfully")

    async def disconnect(self):
        """断开WebSocket连接"""
        logger.info("Disconnecting WebSocket...")

        self._running = False
        self.is_connected = False

        # 取消所有任务
        for task in self._tasks:
            task.cancel()
        self._tasks.clear()

        # 关闭连接
        if self.ws_public and not self.ws_public.closed:
            await self.ws_public.close()
        if self.ws_user and not self.ws_user.closed:
            await self.ws_user.close()

        # 删除Listen Key
        if self.listen_key:
            await self._delete_listen_key()

        if self.session and not self.session.closed:
            await self.session.close()

        logger.info("WebSocket disconnected")

    async def _connect_public_stream(self):
        """连接公共数据流"""
        ws_url = f"{self.settings.BINANCE_WS_URL}"

        self.ws_public = await self.session.ws_connect(ws_url, proxy=self._proxy)

        # 启动消息接收
        self._tasks.add(asyncio.create_task(self._receive_public_messages()))

    async def _connect_user_stream(self):
        """连接用户数据流"""
        if not self.listen_key:
            logger.error("No listen key available")
            return

        ws_url = f"{self.settings.BINANCE_WS_URL}/{self.listen_key}"

        self.ws_user = await self.session.ws_connect(ws_url, proxy=self._proxy)
        self.is_user_stream_connected = True

        # 启动消息接收
        self._tasks.add(asyncio.create_task(self._receive_user_messages()))

    async def _create_listen_key(self):
        """创建Listen Key"""
        url = f"{self.settings.BINANCE_BASE_URL}/api/v3/userDataStream"
        headers = {"X-MBX-APIKEY": self.settings.BINANCE_API_KEY}

        async with self.session.post(url, headers=headers, proxy=self._proxy) as resp:
            if resp.status == 200:
                data = await resp.json()
                self.listen_key = data["listenKey"]
                logger.info("Listen key created")
            else:
                error = await resp.text()
                raise Exception(f"Failed to create listen key: {error}")

    async def _refresh_listen_key(self):
        """刷新Listen Key"""
        if not self.listen_key:
            return

        url = f"{self.settings.BINANCE_BASE_URL}/api/v3/userDataStream"
        headers = {"X-MBX-APIKEY": self.settings.BINANCE_API_KEY}
        params = {"listenKey": self.listen_key}

        async with self.session.put(url, headers=headers, params=params, proxy=self._proxy) as resp:
            if resp.status == 200:
                logger.debug("Listen key refreshed")
            else:
                logger.warning("Failed to refresh listen key, recreating...")
                await self._create_listen_key()

    async def _delete_listen_key(self):
        """删除Listen Key"""
        if not self.listen_key:
            return

        url = f"{self.settings.BINANCE_BASE_URL}/api/v3/userDataStream"
        headers = {"X-MBX-APIKEY": self.settings.BINANCE_API_KEY}
        params = {"listenKey": self.listen_key}

        try:
            async with self.session.delete(url, headers=headers, params=params, proxy=self._proxy) as resp:
                if resp.status == 200:
                    logger.info("Listen key deleted")
        except Exception as e:
            logger.warning(f"Failed to delete listen key: {e}")

    async def subscribe_book_ticker(self, symbol: str):
        """订阅最优挂单"""
        subscribe_msg = {
            "method": "SUBSCRIBE",
            "params": [f"{symbol.lower()}@bookTicker"],
            "id": int(time.time() * 1000),
        }

        if self.ws_public and not self.ws_public.closed:
            await self.ws_public.send_json(subscribe_msg)
            logger.info(f"Subscribed to {symbol} bookTicker")

    async def subscribe_trade(self, symbol: str):
        """订阅逐笔成交"""
        subscribe_msg = {
            "method": "SUBSCRIBE",
            "params": [f"{symbol.lower()}@trade"],
            "id": int(time.time() * 1000),
        }

        if self.ws_public and not self.ws_public.closed:
            await self.ws_public.send_json(subscribe_msg)
            logger.info(f"Subscribed to {symbol} trade")

    async def _receive_public_messages(self):
        """接收公共数据流消息"""
        try:
            async for msg in self.ws_public:
                if not self._running:
                    break

                if msg.type == aiohttp.WSMsgType.TEXT:
                    await self._handle_public_message(msg.data)
                elif msg.type == aiohttp.WSMsgType.PING:
                    await self.ws_public.pong()
                elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                    logger.warning("Public WebSocket closed/error")
                    break

        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Public stream error: {e}")

        # 触发重连
        if self._running:
            await self._reconnect()

    async def _receive_user_messages(self):
        """接收用户数据流消息"""
        try:
            async for msg in self.ws_user:
                if not self._running:
                    break

                if msg.type == aiohttp.WSMsgType.TEXT:
                    await self._handle_user_message(msg.data)
                elif msg.type == aiohttp.WSMsgType.PING:
                    await self.ws_user.pong()
                elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                    logger.warning("User WebSocket closed/error")
                    break

        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"User stream error: {e}")

        self.is_user_stream_connected = False

        # 重连用户流
        if self._running:
            await self._connect_user_stream()

    async def _handle_public_message(self, raw_data: str):
        """处理公共数据流消息"""
        try:
            data = json.loads(raw_data)

            # 忽略订阅确认消息
            if "result" in data:
                return

            # bookTicker消息
            if "b" in data and "a" in data:
                event = {
                    "type": "BOOK_TICKER",
                    "data": {
                        "symbol": data.get("s"),
                        "bid": Decimal(data.get("b", "0")),
                        "bid_qty": Decimal(data.get("B", "0")),
                        "ask": Decimal(data.get("a", "0")),
                        "ask_qty": Decimal(data.get("A", "0")),
                    },
                    "timestamp": datetime.now(),
                }
                await self.event_callback(event)

            # trade消息
            elif data.get("e") == "trade":
                event = {
                    "type": "TRADE",
                    "data": {
                        "symbol": data.get("s"),
                        "price": Decimal(data.get("p", "0")),
                        "quantity": Decimal(data.get("q", "0")),
                        "trade_time": data.get("T"),
                        "is_buyer_maker": data.get("m"),
                    },
                    "timestamp": datetime.now(),
                }
                await self.event_callback(event)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse public message: {e}")

    async def _handle_user_message(self, raw_data: str):
        """处理用户数据流消息"""
        try:
            data = json.loads(raw_data)
            event_type = data.get("e")

            if event_type == "executionReport":
                # 订单更新
                event = {
                    "type": "ORDER_UPDATE",
                    "data": {
                        "symbol": data["s"],
                        "order_id": str(data["i"]),
                        "client_order_id": data["c"],
                        "side": data["S"],
                        "order_type": data["o"],
                        "status": data["X"],
                        "price": Decimal(data["p"]),
                        "quantity": Decimal(data["q"]),
                        "filled": Decimal(data["z"]),
                        "quote_qty": Decimal(data["Z"]),
                        "commission": Decimal(data.get("n", "0")),
                        "commission_asset": data.get("N", ""),
                        "trade_id": data.get("t"),
                        "is_maker": data.get("m", False),
                        "order_time": data["T"],
                    },
                    "timestamp": datetime.now(),
                }
                await self.event_callback(event)

                logger.info(f"Order update: {data['S']} {data['X']} - {data['i']}")

            elif event_type == "outboundAccountPosition":
                # 账户余额更新
                balances = {}
                for b in data["B"]:
                    balances[b["a"]] = {
                        "free": Decimal(b["f"]),
                        "locked": Decimal(b["l"]),
                    }

                event = {
                    "type": "ACCOUNT_UPDATE",
                    "data": {"balances": balances},
                    "timestamp": datetime.now(),
                }
                await self.event_callback(event)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse user message: {e}")
        except Exception as e:
            logger.error(f"Error handling user message: {e}")

    async def _heartbeat_loop(self):
        """心跳循环"""
        while self._running:
            try:
                await asyncio.sleep(180)  # 3分钟

                if self.ws_public and not self.ws_public.closed:
                    await self.ws_public.ping()
                if self.ws_user and not self.ws_user.closed:
                    await self.ws_user.ping()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")

    async def _refresh_listen_key_loop(self):
        """Listen Key刷新循环"""
        while self._running:
            try:
                await asyncio.sleep(30 * 60)  # 30分钟
                await self._refresh_listen_key()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Listen key refresh error: {e}")

    async def _reconnect(self):
        """重新连接"""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            logger.error("Max reconnect attempts reached")
            return

        self.reconnect_attempts += 1
        delay = self.reconnect_delay * self.reconnect_attempts

        logger.info(f"Reconnecting in {delay}s (attempt {self.reconnect_attempts})")
        await asyncio.sleep(delay)

        try:
            await self.disconnect()
            await self.connect()
            await self.subscribe_book_ticker(self.settings.SYMBOL)
        except Exception as e:
            logger.error(f"Reconnect failed: {e}")
            await self._reconnect()
