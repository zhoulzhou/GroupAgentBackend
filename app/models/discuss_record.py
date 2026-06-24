"""研讨归档记录模型 - 对应 groupagent_discuss_record 表"""
import time
import uuid

from sqlalchemy import String, BigInteger, Text, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class DiscussRecord(Base):
    __tablename__ = "groupagent_discuss_record"

    record_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    group_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("groupagent_group.group_id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    agent_list: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    full_chat: Mapped[list | None] = mapped_column(JSON, nullable=True, default=list)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    start_time: Mapped[int | None] = mapped_column(BigInteger, nullable=True, default=None)
    end_time: Mapped[int | None] = mapped_column(BigInteger, nullable=True, default=None)
    create_time: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )