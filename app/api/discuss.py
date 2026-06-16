"""研讨记录模块路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.core.response import ApiResp
from app.services import discuss_service
from app.core.exceptions import NotFoundError

discuss_router = APIRouter(prefix="/discuss", tags=["研讨记录"])


@discuss_router.get("/list", response_model=ApiResp)
async def list_discuss_records(
    group_id: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """分页查询历史研讨记录"""
    result = await discuss_service.list_discuss_records(group_id, page, page_size)
    return ApiResp.success(data=result)


@discuss_router.get("/{record_id}", response_model=ApiResp)
async def get_discuss_record(
    record_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取单条研讨详情"""
    record = await discuss_service.get_discuss_record(record_id)
    if not record:
        raise NotFoundError("研讨记录不存在")
    return ApiResp.success(data=record)