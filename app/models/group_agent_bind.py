"""群组-Agent 绑定关系模型 - 对应 groupagent_group_agent_bind 表"""
import time

from sqlalchemy import String, BigInteger, UniqueConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GroupAgentBind(Base):
    __tablename__ = "groupagent_group_agent_bind"
    __table_args__ = (
        UniqueConstraint("group_id", "agent_id", name="uq_group_agent"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    group_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("groupagent_group.group_id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("groupagent_agent_config.agent_id", ondelete="CASCADE"), nullable=False, index=True
    )
    create_time: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )