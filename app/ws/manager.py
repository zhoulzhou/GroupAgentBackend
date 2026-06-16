"""WebSocket 连接池管理器"""
import asyncio

from fastapi import WebSocket
from loguru import logger


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        self._connections: dict[str, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, group_id: str, websocket: WebSocket) -> None:
        """将连接加入群组连接池"""
        async with self._lock:
            if group_id not in self._connections:
                self._connections[group_id] = set()
            self._connections[group_id].add(websocket)
            logger.info(f"WS 连接加入: group={group_id}, total={len(self._connections[group_id])}")

    async def disconnect(self, group_id: str, websocket: WebSocket) -> None:
        """从群组连接池移除连接"""
        async with self._lock:
            if group_id in self._connections:
                self._connections[group_id].discard(websocket)
                if not self._connections[group_id]:
                    del self._connections[group_id]
                logger.info(f"WS 连接断开: group={group_id}")

    async def broadcast_to_group(self, group_id: str, message: dict | str) -> None:
        """向群组内所有连接广播消息"""
        if group_id not in self._connections:
            return

        import json
        if isinstance(message, dict):
            message = json.dumps(message, ensure_ascii=False)

        dead_connections = set()
        for ws in self._connections[group_id]:
            try:
                await ws.send_text(message)
            except Exception:
                dead_connections.add(ws)

        for ws in dead_connections:
            await self.disconnect(group_id, ws)

    def get_group_count(self, group_id: str) -> int:
        """获取群组在线连接数"""
        if group_id in self._connections:
            return len(self._connections[group_id])
        return 0


manager = ConnectionManager()