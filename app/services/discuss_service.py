"""研讨记录业务逻辑层"""
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.discuss_record import DiscussRecord
from app.dependencies import async_session_factory


async def save_discuss_record(data: dict) -> DiscussRecord:
    """保存研讨记录"""
    async with async_session_factory() as db:
        record = DiscussRecord(**data)
        db.add(record)
        await db.commit()
        await db.refresh(record)
        return record


async def list_discuss_records(
    group_id: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """分页查询研讨记录"""
    async with async_session_factory() as db:
        query = select(DiscussRecord)
        count_query = select(func.count(DiscussRecord.record_id))

        if group_id:
            query = query.where(DiscussRecord.group_id == group_id)
            count_query = count_query.where(DiscussRecord.group_id == group_id)

        count_result = await db.execute(count_query)
        total = count_result.scalar() or 0

        offset = (page - 1) * page_size
        result = await db.execute(
            query.order_by(desc(DiscussRecord.create_time))
            .offset(offset)
            .limit(page_size)
        )
        records = result.scalars().all()

        return {
            "list": [
                {
                    "record_id": r.record_id,
                    "group_id": r.group_id,
                    "topic": r.topic,
                    "agent_list": r.agent_list or [],
                    "summary": r.summary,
                    "start_time": r.start_time,
                    "end_time": r.end_time,
                }
                for r in records
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
        }


async def get_discuss_record(record_id: str) -> dict | None:
    """获取单条研讨详情"""
    async with async_session_factory() as db:
        result = await db.execute(
            select(DiscussRecord).where(DiscussRecord.record_id == record_id)
        )
        record = result.scalar_one_or_none()
        if not record:
            return None

        return {
            "record_id": record.record_id,
            "group_id": record.group_id,
            "topic": record.topic,
            "agent_list": record.agent_list or [],
            "full_chat": record.full_chat or [],
            "summary": record.summary,
            "start_time": record.start_time,
            "end_time": record.end_time,
        }