"""消息模块 HTTP 路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.schemas.common import ApiResp
from app.schemas.message import ChatMessageOut
from app.services import message_service

message_router = APIRouter(tags=["消息模块"])


@message_router.get("/group/{group_id}/message", response_model=ApiResp)
async def get_group_messages(
    group_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """分页获取群组历史消息"""
    result = await message_service.get_group_messages(group_id, page, page_size)
    return ApiResp.success(data=result)