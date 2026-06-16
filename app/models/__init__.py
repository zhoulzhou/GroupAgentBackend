"""统一导入所有模型，供 Alembic 自动发现"""
from app.models.base import Base
from app.models.user import User
from app.models.group import Group
from app.models.agent_config import AgentConfig
from app.models.group_agent_bind import GroupAgentBind
from app.models.group_message import GroupMessage
from app.models.discuss_record import DiscussRecord

__all__ = [
    "Base",
    "User",
    "Group",
    "AgentConfig",
    "GroupAgentBind",
    "GroupMessage",
    "DiscussRecord",
]