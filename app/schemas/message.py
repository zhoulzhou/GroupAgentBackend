"""消息模块 Pydantic 模型 - 与前端 TS ChatMessage 对齐"""
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class SenderInfo(BaseModel):
    """发送者信息（对齐前端 TS SenderInfo）"""
    uid: str
    name: str
    type: Literal["human", "agent"]
    agent_id: str | None = None


class MessageMeta(BaseModel):
    """消息元数据（对齐前端 TS MessageMeta）"""
    is_discuss_command: bool = False


class ChatMessageOut(BaseModel):
    """聊天消息输出（对齐前端 TS ChatMessage）"""
    msg_id: str
    group_id: str
    sender: SenderInfo
    content: str
    attachments: list[str] | None = None
    timestamp: int
    meta: MessageMeta = MessageMeta()

    @model_validator(mode="before")
    @classmethod
    def from_orm_obj(cls, data):
        # 将扁平 ORM 字段映射为嵌套结构
        if isinstance(data, dict):
            return data
        # ORM 对象
        return {
            "msg_id": data.msg_id,
            "group_id": data.group_id,
            "content": data.content,
            "attachments": data.attachments,
            "timestamp": data.timestamp,
            "sender": {
                "uid": data.sender_uid,
                "name": data.sender_name,
                "type": data.sender_type,
                "agent_id": data.sender_agent_id,
            },
            "meta": {
                "is_discuss_command": data.is_discuss_command,
            },
        }

    class Config:
        from_attributes = True


class SendChatRequest(BaseModel):
    """发送聊天消息请求"""
    content: str = Field(..., min_length=1, max_length=5000)
    attachments: list[str] = []


class WsMessage(BaseModel):
    """WebSocket 顶层消息结构"""
    type: str
    data: dict | None = None
