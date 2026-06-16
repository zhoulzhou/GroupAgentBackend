"""消息模块 Pydantic 模型 - 与前端 TS ChatMessage 对齐"""
from pydantic import BaseModel, Field


class SenderInfo(BaseModel):
    """发送者信息（对齐前端 TS SenderInfo）"""
    uid: str
    name: str
    type: str  # human / agent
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
    attachments: list[str] = []
    timestamp: int
    meta: MessageMeta = MessageMeta()

    class Config:
        from_attributes = True


class SendChatRequest(BaseModel):
    """发送聊天消息请求"""
    content: str = Field(..., min_length=1)
    attachments: list[str] = []


class WsMessage(BaseModel):
    """WebSocket 顶层消息结构"""
    type: str
    data: dict | None = None