"""种子数据脚本 - 创建默认管理员用户和示例 Agent 配置"""
import asyncio
import sys
import os

# 确保项目根目录在 Python Path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from loguru import logger

from app.dependencies import async_session_factory
from app.models.user import User
from app.models.group import Group
from app.models.agent_config import AgentConfig
from app.models.group_agent_bind import GroupAgentBind
from app.core.security import hash_password


async def seed_users() -> str:
    """创建默认管理员用户"""
    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.username == "admin"))
        existing = result.scalar_one_or_none()

        if existing:
            logger.info("管理员用户已存在，跳过创建")
            return existing.uid

        admin = User(
            username="admin",
            password_hash=hash_password("admin123"),
            avatar=None,
            is_admin=True,
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        logger.info("默认管理员用户已创建")
        return admin.uid


async def seed_agents() -> list[str]:
    """创建示例 Agent 配置"""
    sample_agents = [
        {
            "name": "产品经理",
            "avatar": None,
            "system_prompt": "你是一位资深产品经理，擅长从用户需求、市场趋势和商业价值角度分析问题。"
                            "在讨论中，你需要关注产品定位、用户痛点、功能优先级和商业模式。"
                            "请用专业、清晰的语言表达你的观点，并善于提出有建设性的问题。",
            "llm_provider": "deepseek",
            "llm_model": "deepseek-chat",
            "llm_api_key": os.getenv("DEMO_LLM_API_KEY", ""),
            "enable_web_search": True,
        },
        {
            "name": "技术架构师",
            "avatar": None,
            "system_prompt": "你是一位经验丰富的技术架构师，专注于系统设计、技术选型和工程实现。"
                            "在讨论中，你需要从技术可行性、架构扩展性、性能和安全角度评估方案。"
                            "请用专业的技术语言，给出具体的技术建议和实现路径。",
            "llm_provider": "deepseek",
            "llm_model": "deepseek-chat",
            "llm_api_key": os.getenv("DEMO_LLM_API_KEY", ""),
            "enable_web_search": True,
        },
        {
            "name": "数据分析师",
            "avatar": None,
            "system_prompt": "你是一位严谨的数据分析师，善于用数据和事实说话。"
                            "在讨论中，你需要关注数据指标、用户行为分析、市场数据和竞品分析。"
                            "请用数据驱动的思维方式，给出有数据支撑的观点和建议。",
            "llm_provider": "deepseek",
            "llm_model": "deepseek-chat",
            "llm_api_key": os.getenv("DEMO_LLM_API_KEY", ""),
            "enable_web_search": True,
        },
    ]

    agent_ids = []
    new_agents = []
    async with async_session_factory() as db:
        for agent_data in sample_agents:
            result = await db.execute(
                select(AgentConfig).where(AgentConfig.name == agent_data["name"])
            )
            existing = result.scalar_one_or_none()

            if existing:
                logger.info(f"Agent [{agent_data['name']}] 已存在，跳过创建")
                agent_ids.append(existing.agent_id)
                continue

            agent = AgentConfig(**agent_data)
            db.add(agent)
            new_agents.append(agent)

        # 统一提交（单事务批量提交）
        await db.commit()

        # 刷新新创建的 Agent 以获取 agent_id
        for agent in new_agents:
            await db.refresh(agent)
            agent_ids.append(agent.agent_id)
            logger.info(f"已创建 Agent: {agent.name} ({agent.agent_id})")

    return agent_ids


async def seed_group(owner_uid: str, agent_ids: list[str]) -> None:
    """创建默认群组并绑定 Agent"""
    async with async_session_factory() as db:
        result = await db.execute(
            select(Group).where(Group.group_name == "默认研讨群组")
        )
        existing = result.scalar_one_or_none()

        if existing:
            logger.info("默认群组已存在，跳过创建")
            group_id = existing.group_id
        else:
            group = Group(
                group_name="默认研讨群组",
                desc="系统默认创建的研讨群组，你可以在这里开始多 Agent 讨论",
                owner_uid=owner_uid,
            )
            db.add(group)
            await db.commit()
            await db.refresh(group)
            group_id = group.group_id
            logger.info(f"已创建默认群组: {group.group_name} ({group_id})")

        # 绑定 Agent
        for agent_id in agent_ids:
            bind_result = await db.execute(
                select(GroupAgentBind).where(
                    GroupAgentBind.group_id == group_id,
                    GroupAgentBind.agent_id == agent_id,
                )
            )
            if bind_result.scalar_one_or_none():
                continue

            bind = GroupAgentBind(group_id=group_id, agent_id=agent_id)
            db.add(bind)

        await db.commit()
        logger.info(f"群组已绑定 {len(agent_ids)} 个 Agent")


async def main():
    """执行种子数据初始化"""
    logger.info("开始初始化种子数据...")

    # 创建管理员用户
    admin_uid = await seed_users()

    # 创建示例 Agent
    agent_ids = await seed_agents()

    # 创建默认群组
    await seed_group(admin_uid, agent_ids)

    logger.info("种子数据初始化完成！")
    logger.info("默认管理员用户已创建")
    logger.info(f"已创建 {len(agent_ids)} 个示例 Agent")
    logger.info("已创建默认群组，绑定全部示例 Agent")


if __name__ == "__main__":
    asyncio.run(main())