"""消息业务逻辑层"""
import time
import uuid

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.group_message import GroupMessage
from app.dependencies import async_session_factory


async def save_message(message) -> dict:
    """持久化聊天消息"""
    msg_id = str(uuid.uuid4())
    timestamp = int(time.time() * 1000)

    async with async_session_factory() as db:
        db_msg = GroupMessage(
            msg_id=msg_id,
            group_id=message.group_id,
            sender_uid=message.sender.uid,
            sender_name=message.sender.name,
            sender_type=message.sender.type,
            sender_agent_id=message.sender.agent_id,
            content=message.content,
            attachments=message.attachments,
            timestamp=timestamp,
            is_discuss_command=message.meta.is_discuss_command,
        )
        db.add(db_msg)
        await db.commit()

    return {
        "msg_id": msg_id,
        "group_id": message.group_id,
        "sender": {
            "uid": message.sender.uid,
            "name": message.sender.name,
            "type": message.sender.type,
            "agent_id": message.sender.agent_id,
        },
        "content": message.content,
        "attachments": message.attachments,
        "timestamp": timestamp,
        "meta": {"is_discuss_command": message.meta.is_discuss_command},
    }


async def get_group_messages(
    group_id: str,
    page: int = 1,
    page_size: int = 50,
) -> dict:
    """分页获取群组历史消息"""
    async with async_session_factory() as db:
        count_result = await db.execute(
            select(func.count(GroupMessage.msg_id))
            .where(GroupMessage.group_id == group_id)
        )
        total = count_result.scalar() or 0

        offset = (page - 1) * page_size
        result = await db.execute(
            select(GroupMessage)
            .where(GroupMessage.group_id == group_id)
            .order_by(desc(GroupMessage.timestamp))
            .offset(offset)
            .limit(page_size)
        )
        messages = result.scalars().all()

        msg_list = []
        for msg in reversed(messages):
            msg_list.append({
                "msg_id": msg.msg_id,
                "group_id": msg.group_id,
                "sender": {
                    "uid": msg.sender_uid,
                    "name": msg.sender_name,
                    "type": msg.sender_type,
                    "agent_id": msg.sender_agent_id,
                },
                "content": msg.content,
                "attachments": msg.attachments or [],
                "timestamp": msg.timestamp,
                "meta": {"is_discuss_command": msg.is_discuss_command},
            })

        return {
            "list": msg_list,
            "page": page,
            "page_size": page_size,
            "total": total,
        }