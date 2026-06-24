"""Agent 配置业务逻辑层"""
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_config import AgentConfig
from app.models.group_agent_bind import GroupAgentBind
from app.schemas.agent import AgentConfigCreate, AgentConfigUpdate
from app.core.exceptions import NotFoundError, ParamValidationError


async def list_agents(db: AsyncSession, page: int = 1, page_size: int = 20) -> dict:
    """获取全部 Agent 配置（分页）"""
    count_result = await db.execute(
        select(func.count(AgentConfig.agent_id))
    )
    total = count_result.scalar() or 0

    offset = (page - 1) * page_size
    result = await db.execute(
        select(AgentConfig)
        .order_by(AgentConfig.create_time.desc())
        .offset(offset)
        .limit(page_size)
    )
    agents = list(result.scalars().all())

    return {
        "list": agents,
        "page": page,
        "page_size": page_size,
        "total": total,
    }


async def create_agent(db: AsyncSession, data: AgentConfigCreate) -> AgentConfig:
    """新增 Agent"""
    agent = AgentConfig(
        name=data.name,
        avatar=data.avatar,
        system_prompt=data.system_prompt,
        llm_provider=data.llm_provider,
        llm_model=data.llm_model,
        llm_api_key=data.llm_api_key,
        enable_web_search=data.enable_web_search,
        status=data.status,
    )
    db.add(agent)
    await db.flush()
    await db.refresh(agent)
    return agent


async def update_agent(db: AsyncSession, agent_id: str, data: AgentConfigUpdate) -> AgentConfig:
    """编辑 Agent"""
    result = await db.execute(select(AgentConfig).where(AgentConfig.agent_id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise NotFoundError("Agent 不存在")

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)

    await db.flush()
    await db.refresh(agent)
    return agent


async def update_agent_status(db: AsyncSession, agent_id: str, status: bool) -> AgentConfig:
    """启用/停用 Agent"""
    result = await db.execute(select(AgentConfig).where(AgentConfig.agent_id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise NotFoundError("Agent 不存在")

    agent.status = status
    await db.flush()
    await db.refresh(agent)
    return agent


async def delete_agent(db: AsyncSession, agent_id: str) -> None:
    """删除 Agent（检查绑定关系）"""
    result = await db.execute(select(AgentConfig).where(AgentConfig.agent_id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise NotFoundError("Agent 不存在")

    # 检查是否已绑定群组（一个 Agent 可能绑定到多个群组，使用 first 而非 scalar_one_or_none）
    bind_result = await db.execute(
        select(GroupAgentBind).where(GroupAgentBind.agent_id == agent_id)
    )
    if bind_result.first():
        raise ParamValidationError("该 Agent 已绑定群组，请先解绑后再删除")

    await db.delete(agent)
    await db.flush()


async def get_agent_by_id(db: AsyncSession, agent_id: str) -> AgentConfig | None:
    """根据 ID 查询 Agent"""
    result = await db.execute(select(AgentConfig).where(AgentConfig.agent_id == agent_id))
    return result.scalar_one_or_none()


async def get_group_bindings(db: AsyncSession, group_id: str) -> list[AgentConfig]:
    """查询群组绑定的 Agent 列表"""
    result = await db.execute(
        select(AgentConfig)
        .join(GroupAgentBind, GroupAgentBind.agent_id == AgentConfig.agent_id)
        .where(GroupAgentBind.group_id == group_id)
    )
    return list(result.scalars().all())


async def update_group_bindings(db: AsyncSession, group_id: str, agent_ids: list[str]) -> list[AgentConfig]:
    """更新群组绑定的 Agent 列表"""
    # 校验数量
    if len(agent_ids) < 1 or len(agent_ids) > 5:
        raise ParamValidationError("绑定 Agent 数量必须在 1~5 之间")

    # 批量校验所有 Agent 存在且启用
    result = await db.execute(
        select(AgentConfig).where(AgentConfig.agent_id.in_(agent_ids))
    )
    agents = result.scalars().all()
    if len(agents) != len(agent_ids):
        raise NotFoundError("部分 Agent 不存在")
    for agent in agents:
        if not agent.status:
            raise ParamValidationError(f"Agent {agent.agent_id} 未启用，无法绑定")

    # 删除旧绑定
    old_binds = await db.execute(
        select(GroupAgentBind).where(GroupAgentBind.group_id == group_id)
    )
    for bind in old_binds.scalars().all():
        await db.delete(bind)

    # 创建新绑定
    for aid in agent_ids:
        bind = GroupAgentBind(group_id=group_id, agent_id=aid)
        db.add(bind)

    await db.flush()

    # 返回最新绑定列表
    return await get_group_bindings(db, group_id)