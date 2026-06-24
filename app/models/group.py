"""群组模型 - 对应 groupagent_group 表"""
import time
import uuid

from sqlalchemy import String, BigInteger, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Group(Base):
    __tablename__ = "groupagent_group"

    group_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    group_name: Mapped[str] = mapped_column(String(200), nullable=False)
    desc: Mapped[str | None] = mapped_column(Text, nullable=True)
    create_time: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )
    update_time: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )
    owner_uid: Mapped[str] = mapped_column(
        String(36), ForeignKey("groupagent_user.uid", ondelete="CASCADE"), nullable=False, index=True
    )