"""Agent 配置模块路由"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.core.response import ApiResp
from app.schemas.agent import (
    AgentConfigOut,
    AgentConfigCreate,
    AgentConfigUpdate,
    AgentStatusUpdate,
)
from app.services import agent_service

agent_router = APIRouter(prefix="/agent", tags=["Agent 配置"])


@agent_router.get("/list", response_model=ApiResp[list[AgentConfigOut]])
async def list_agents(db: AsyncSession = Depends(get_db)):
    """获取全部 Agent 配置"""
    agents = await agent_service.list_agents(db)
    return ApiResp.success(data=[AgentConfigOut.model_validate(a) for a in agents])


@agent_router.post("/create", response_model=ApiResp[AgentConfigOut])
async def create_agent(
    req: AgentConfigCreate,
    db: AsyncSession = Depends(get_db),
):
    """新增 Agent"""
    agent = await agent_service.create_agent(db, req)
    return ApiResp.success(data=AgentConfigOut.model_validate(agent))


@agent_router.put("/{agent_id}", response_model=ApiResp[AgentConfigOut])
async def update_agent(
    agent_id: str,
    req: AgentConfigUpdate,
    db: AsyncSession = Depends(get_db),
):
    """编辑 Agent"""
    agent = await agent_service.update_agent(db, agent_id, req)
    return ApiResp.success(data=AgentConfigOut.model_validate(agent))


@agent_router.put("/{agent_id}/status", response_model=ApiResp[AgentConfigOut])
async def update_agent_status(
    agent_id: str,
    req: AgentStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """启用/停用 Agent"""
    agent = await agent_service.update_agent_status(db, agent_id, req.status)
    return ApiResp.success(data=AgentConfigOut.model_validate(agent))


@agent_router.delete("/{agent_id}", response_model=ApiResp)
async def delete_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    """删除 Agent"""
    await agent_service.delete_agent(db, agent_id)
    return ApiResp.success(msg="Agent 已删除")