"""WebSocket 路由接入点"""
import asyncio
import json
from urllib.parse import parse_qs

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from app.core.security import verify_token
from app.ws.manager import manager
from app.ws.handler import handle_message
from app.utils.redis_client import subscribe

ws_router = APIRouter()

# 保存 listener_task 强引用，防止被 GC 回收
_listener_tasks: set[asyncio.Task] = set()


@ws_router.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """WebSocket 聊天端点"""
    query_params = parse_qs(websocket.scope.get("query_string", b"").decode())
    token = query_params.get("token", [None])[0]
    group_id = query_params.get("group_id", [None])[0]

    if not token or not group_id:
        await websocket.close(code=4001, reason="缺少 token 或 group_id 参数")
        return

    # 标准方式处理 token 前缀
    token = token.removeprefix("Bearer+").removeprefix("Bearer ").strip()

    try:
        payload = verify_token(token)
        user_info = {
            "uid": payload.get("uid"),
            "username": payload.get("username", "未知用户"),
            "is_admin": payload.get("is_admin", False),
        }
    except Exception as e:
        logger.warning(f"WS Token 校验失败: {e}")
        await websocket.close(code=4001, reason="Token 无效或已过期")
        return

    await websocket.accept()
    await manager.connect(group_id, websocket)
    logger.info(f"WS 连接建立: user={user_info['username']}, group={group_id}")

    async def redis_listener():
        """监听 Redis 频道并广播到本地 WebSocket 连接（带重连）"""
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                async for msg in subscribe(f"im_group_broadcast:{group_id}"):
                    await manager.broadcast_to_group(group_id, msg)
                break
            except Exception as e:
                logger.error(f"Redis 监听异常 (第 {attempt} 次): {e}")
                if attempt < max_retries:
                    await asyncio.sleep(5)
                else:
                    logger.error("Redis 监听重试次数已耗尽，停止监听")

    listener_task = asyncio.create_task(redis_listener())
    _listener_tasks.add(listener_task)
    listener_task.add_done_callback(_listener_tasks.discard)

    try:
        while True:
            raw_text = await websocket.receive_text()
            await handle_message(websocket, raw_text, group_id, user_info)
    except WebSocketDisconnect:
        logger.info(f"WS 连接断开: user={user_info['username']}, group={group_id}")
    except Exception as e:
        logger.error(f"WS 异常: {e}")
        try:
            close_tip = json.dumps({
                "type": "close_tip",
                "data": {"code": 4001, "msg": "连接异常关闭"},
            }, ensure_ascii=False)
            await websocket.send_text(close_tip)
        except Exception:
            pass
    finally:
        listener_task.cancel()
        try:
            await listener_task
        except asyncio.CancelledError:
            pass
        await manager.disconnect(group_id, websocket)