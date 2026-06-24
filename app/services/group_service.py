"""群组业务逻辑层"""
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.group import Group
from app.models.group_agent_bind import GroupAgentBind
from app.models.agent_config import AgentConfig
from app.schemas.group import GroupCreate


async def list_groups(db: AsyncSession, page: int = 1, page_size: int = 20) -> dict:
    """获取全部群组列表（分页）"""
    count_result = await db.execute(select(func.count(Group.group_id)))
    total = count_result.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        select(Group)
        .order_by(Group.create_time.desc())
        .offset(offset)
        .limit(page_size)
    )
    groups = list(result.scalars().all())

    return {
        "list": groups,
        "page": page,
        "page_size": page_size,
        "total": total,
    }


async def create_group(db: AsyncSession, data: GroupCreate, owner_uid: str) -> Group:
    """创建群组"""
    group = Group(
        group_name=data.group_name,
        desc=data.desc,
        owner_uid=owner_uid,
    )
    db.add(group)
    await db.flush()
    await db.refresh(group)
    return group


async def get_group_detail(db: AsyncSession, group_id: str) -> dict | None:
    """获取群组详情（含绑定的 Agent 列表）"""
    result = await db.execute(select(Group).where(Group.group_id == group_id))
    group = result.scalar_one_or_none()

    if not group:
        return None

    bind_result = await db.execute(
        select(GroupAgentBind, AgentConfig)
        .join(AgentConfig, GroupAgentBind.agent_id == AgentConfig.agent_id)
        .where(GroupAgentBind.group_id == group_id)
    )
    bind_rows = bind_result.all()

    bind_agents = []
    for bind, agent in bind_rows:
        bind_agents.append({
            "agent_id": agent.agent_id,
            "name": agent.name,
            "avatar": agent.avatar,
            "system_prompt": agent.system_prompt,
            "llm_provider": agent.llm_provider,
            "llm_model": agent.llm_model,
            "enable_web_search": agent.enable_web_search,
            "status": agent.status,
            "create_time": agent.create_time,
        })

    return {
        "group_id": group.group_id,
        "group_name": group.group_name,
        "desc": group.desc,
        "create_time": group.create_time,
        "owner_uid": group.owner_uid,
        "bind_agents": bind_agents,
    }


async def check_group_owner(db: AsyncSession, group_id: str, uid: str) -> bool:
    """检查指定用户是否为群组 owner"""
    result = await db.execute(
        select(Group.owner_uid).where(Group.group_id == group_id)
    )
    owner_uid = result.scalar_one_or_none()
    return owner_uid == uid if owner_uid else False