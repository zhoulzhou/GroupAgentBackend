"""WebSocket 连接池管理器"""
import asyncio
import json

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
        # 持锁拷贝连接列表快照后释放锁再发送，避免长时间持锁
        async with self._lock:
            connections = self._connections.get(group_id)
            if not connections:
                return
            snapshot = set(connections)

        if isinstance(message, dict):
            message = json.dumps(message, ensure_ascii=False)

        dead_connections = set()
        for ws in snapshot:
            try:
                await ws.send_text(message)
            except Exception:
                dead_connections.add(ws)

        # 批量清理死连接：在持锁状态下一次性 difference_update
        if dead_connections:
            async with self._lock:
                conns = self._connections.get(group_id)
                if conns:
                    conns.difference_update(dead_connections)
                    if not conns:
                        del self._connections[group_id]

    async def get_group_count(self, group_id: str) -> int:
        """获取群组在线连接数"""
        async with self._lock:
            connections = self._connections.get(group_id)
            return len(connections) if connections else 0


manager = ConnectionManager()
