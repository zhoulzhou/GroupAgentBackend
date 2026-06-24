"""WebSocket 消息处理分发"""
import json
import re

from fastapi import WebSocket
from loguru import logger

from app.ws.manager import manager
from app.services.message_service import save_message
from app.utils.redis_client import publish, push_discuss_task
from app.schemas.message import ChatMessageOut, SenderInfo, MessageMeta


async def handle_message(websocket: WebSocket, raw_text: str, group_id: str, user_info: dict) -> None:
    """处理客户端发送的 WebSocket 消息"""
    try:
        msg = json.loads(raw_text)
        msg_type = msg.get("type", "")
        data = msg.get("data", {})

        if msg_type == "ping":
            await websocket.send_text(json.dumps({"type": "pong"}, ensure_ascii=False))

        elif msg_type == "send_chat":
            await _handle_send_chat(websocket, data, group_id, user_info)

        else:
            logger.warning(f"未知 WS 消息类型: {msg_type}")

    except json.JSONDecodeError:
        logger.warning(f"无效的 JSON 消息: {raw_text[:100]}")
    except Exception as e:
        logger.error(f"WS 消息处理异常: {e}", exc_info=True)


async def _handle_send_chat(
    websocket: WebSocket,
    data: dict,
    group_id: str,
    user_info: dict,
) -> None:
    """处理发送聊天消息"""
    content = str(data.get("content", "")).strip()
    attachments = data.get("attachments", [])

    if not content:
        return

    # 用正则精确匹配讨论命令
    is_discuss_command = False
    topic = ""
    match = re.match(r"^开始讨论[：:]\s*(.+)$", content)
    if match:
        is_discuss_command = True
        topic = match.group(1).strip()

    message = ChatMessageOut(
        msg_id="",
        group_id=group_id,
        sender=SenderInfo(
            uid=user_info.get("uid"),
            name=user_info.get("username"),
            type="human",
        ),
        content=content,
        attachments=attachments,
        timestamp=0,
        meta=MessageMeta(is_discuss_command=is_discuss_command),
    )

    saved_msg = await save_message(message)

    broadcast_data = {
        "type": "chat",
        "data": {
            "msg_id": saved_msg["msg_id"],
            "group_id": saved_msg["group_id"],
            "sender": {
                "uid": saved_msg["sender"]["uid"],
                "name": saved_msg["sender"]["name"],
                "type": saved_msg["sender"]["type"],
                "agent_id": saved_msg["sender"].get("agent_id"),
            },
            "content": saved_msg["content"],
            "attachments": saved_msg["attachments"],
            "timestamp": saved_msg["timestamp"],
            "meta": saved_msg["meta"],
        },
    }

    await publish(f"im_group_broadcast:{group_id}", broadcast_data)

    if is_discuss_command and topic:
        await push_discuss_task(group_id, topic)