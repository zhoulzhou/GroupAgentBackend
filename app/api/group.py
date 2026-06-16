﻿"""群组模块路由"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.core.response import ApiResp
from app.schemas.group import GroupOut, GroupCreate, GroupDetail
from app.schemas.agent import AgentConfigOut, GroupAgentBindOut, BindAgentRequest
from app.services import group_service
from app.services import agent_service
from app.models.user import User
from app.core.exceptions import NotFoundError

group_router = APIRouter(prefix="/group", tags=["群组模块"])


@group_router.get("/list", response_model=ApiResp[list[GroupOut]])
async def list_groups(db: AsyncSession = Depends(get_db)):
    """获取群组列表"""
    groups = await group_service.list_groups(db)
    return ApiResp.success(data=[GroupOut.model_validate(g) for g in groups])


@group_router.post("/create", response_model=ApiResp[GroupOut])
async def create_group(
    req: GroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建群组"""
    group = await group_service.create_group(db, req, current_user.uid)
    return ApiResp.success(data=GroupOut.model_validate(group))


@group_router.get("/{group_id}", response_model=ApiResp[GroupDetail])
async def get_group_detail(
    group_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取群组详情"""
    detail = await group_service.get_group_detail(db, group_id)
    if not detail:
        raise NotFoundError("群组不存在")
    return ApiResp.success(data=GroupDetail(**detail))


@group_router.get("/{group_id}/bind_agent", response_model=ApiResp[list[GroupAgentBindOut]])
async def get_group_bindings(
    group_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取群组绑定的 Agent 列表"""
    agents = await agent_service.get_group_bindings(db, group_id)
    bind_list = [
        GroupAgentBindOut(
            group_id=group_id,
            agent_id=a.agent_id,
            agent_info=AgentConfigOut.model_validate(a),
        )
        for a in agents
    ]
    return ApiResp.success(data=bind_list)


@group_router.post("/{group_id}/bind_agent", response_model=ApiResp[list[GroupAgentBindOut]])
async def update_group_bindings(
    group_id: str,
    req: BindAgentRequest,
    db: AsyncSession = Depends(get_db),
):
    """更新群组绑定 Agent 列表"""
    agents = await agent_service.update_group_bindings(db, group_id, req.agent_ids)
    bind_list = [
        GroupAgentBindOut(
            group_id=group_id,
            agent_id=a.agent_id,
            agent_info=AgentConfigOut.model_validate(a),
        )
        for a in agents
    ]
    return ApiResp.success(data=bind_list)
