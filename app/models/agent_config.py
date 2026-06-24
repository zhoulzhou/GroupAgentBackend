"""Agent 配置模型 - 对应 groupagent_agent_config 表"""
import time
import uuid

from sqlalchemy import String, Boolean, BigInteger, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class AgentConfig(Base):
    __tablename__ = "groupagent_agent_config"

    agent_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(500), nullable=True)
    system_prompt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    llm_provider: Mapped[str] = mapped_column(String(50), nullable=False)  # deepseek/claude/qwen/glm/doubao
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False)
    llm_api_key: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    enable_web_search: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("1"))  # True启用 False停用
    create_time: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )
    update_time: Mapped[int] = mapped_column(
        BigInteger, default=lambda: int(time.time() * 1000)
    )