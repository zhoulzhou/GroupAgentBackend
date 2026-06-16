"""群聊消息模型 - 对应 groupagent_group_message 表"""
import time
import uuid

from sqlalchemy import String, Boolean, BigInteger, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GroupMessage(Base):
    __tablename__ = "groupagent_group_message"

    msg_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    group_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    sender_uid: Mapped[str] = mapped_column(String(36), nullable=False)
    sender_name: Mapped[str] = mapped_column(String(100), nullable=False)
    sender_type: Mapped[str] = mapped_column(String(20), nullable=False)  # human / agent
    sender_agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    attachments: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    timestamp: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )
    is_discuss_command: Mapped[bool] = mapped_column(Boolean, default=False)