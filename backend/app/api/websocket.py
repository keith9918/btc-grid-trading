"""
WebSocket管理器 - 向前端推送实时数据
"""

from fastapi import WebSocket
from typing import Dict, Set, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import json
from loguru import logger


@dataclass
class WebSocketClient:
    websocket: WebSocket
    subscriptions: Set[str] = field(default_factory=lambda: {"status", "price"})
    connected_at: datetime = field(default_factory=datetime.now)


class WebSocketManager:
    """WebSocket连接管理器"""

    def __init__(self):
        self.clients: Dict[str, WebSocketClient] = {}
        self.broadcast_queue: asyncio.Queue = asyncio.Queue()
        self._broadcast_task: Optional[asyncio.Task] = None

    async def connect(self, websocket: WebSocket) -> str:
        """接受新的WebSocket连接"""
        await websocket.accept()

        client_id = f"client_{id(websocket)}_{datetime.now().timestamp()}"
        self.clients[client_id] = WebSocketClient(
            websocket=websocket,
            subscriptions={"status", "price", "orders", "position", "pnl", "trades"},
        )

        # 启动广播任务
        if self._broadcast_task is None or self._broadcast_task.done():
            self._broadcast_task = asyncio.create_task(self._broadcast_loop())

        # 发送欢迎消息
        await self._send_to_client(client_id, {
            "type": "connected",
            "client_id": client_id,
            "message": "Connected to BTC Grid Trading System",
        })

        logger.info(f"WebSocket client connected: {client_id}")
        return client_id

    def disconnect(self, websocket: WebSocket):
        """断开WebSocket连接"""
        client_id = None
        for cid, client in self.clients.items():
            if client.websocket == websocket:
                client_id = cid
                break

        if client_id:
            del self.clients[client_id]
            logger.info(f"WebSocket client disconnected: {client_id}")

    async def handle_client_message(self, websocket: WebSocket, message: str):
        """处理客户端消息"""
        try:
            data = json.loads(message)
            action = data.get("action")

            client_id = None
            for cid, client in self.clients.items():
                if client.websocket == websocket:
                    client_id = cid
                    break

            if not client_id:
                return

            if action == "subscribe":
                channels = data.get("channels", [])
                self.clients[client_id].subscriptions.update(channels)
                await self._send_to_client(client_id, {
                    "type": "subscribed",
                    "channels": list(self.clients[client_id].subscriptions),
                })

            elif action == "unsubscribe":
                channels = data.get("channels", [])
                self.clients[client_id].subscriptions -= set(channels)
                await self._send_to_client(client_id, {
                    "type": "unsubscribed",
                    "channels": channels,
                })

            elif action == "ping":
                await self._send_to_client(client_id, {
                    "type": "pong",
                    "timestamp": datetime.now().isoformat(),
                })

        except json.JSONDecodeError:
            pass

    async def _send_to_client(self, client_id: str, data: dict):
        """发送消息到指定客户端"""
        if client_id in self.clients:
            try:
                await self.clients[client_id].websocket.send_json(data)
            except Exception:
                del self.clients[client_id]

    async def broadcast(self, channel: str, data: dict):
        """广播消息到订阅了指定频道的所有客户端"""
        await self.broadcast_queue.put({
            "channel": channel,
            "data": data,
            "timestamp": datetime.now().isoformat(),
        })

    async def _broadcast_loop(self):
        """广播循环"""
        while True:
            try:
                message = await self.broadcast_queue.get()
                channel = message["channel"]

                disconnected = []

                for client_id, client in self.clients.items():
                    if channel in client.subscriptions or "all" in client.subscriptions:
                        try:
                            await client.websocket.send_json({
                                "type": "broadcast",
                                "channel": channel,
                                "data": message["data"],
                                "timestamp": message["timestamp"],
                            })
                        except Exception:
                            disconnected.append(client_id)

                for client_id in disconnected:
                    if client_id in self.clients:
                        del self.clients[client_id]

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Broadcast error: {e}")

    def get_client_count(self) -> int:
        """获取当前连接数"""
        return len(self.clients)


# 全局单例
ws_manager = WebSocketManager()
