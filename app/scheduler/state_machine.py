"""研讨状态机 - 管理群组研讨 IDLE / RUNNING / FINISHED 三态"""
from enum import Enum
from loguru import logger

from app.utils.redis_client import redis_get, redis_set, redis_delete


class DiscussStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    FINISHED = "finished"


STATUS_KEY_PREFIX = "discuss_status"


def _status_key(group_id: str) -> str:
    return f"{STATUS_KEY_PREFIX}:{group_id}"


async def get_status(group_id: str) -> DiscussStatus:
    """查询当前研讨状态"""
    value = await redis_get(_status_key(group_id))
    if value:
        return DiscussStatus(value)
    return DiscussStatus.IDLE


async def transition(group_id: str, new_status: DiscussStatus) -> None:
    """状态转换"""
    old_status = await get_status(group_id)
    logger.info(f"研讨状态转换: group={group_id}, {old_status.value} -> {new_status.value}")
    if new_status == DiscussStatus.IDLE:
        await redis_delete(_status_key(group_id))
    else:
        await redis_set(_status_key(group_id), new_status.value)


async def is_running(group_id: str) -> bool:
    """检查是否正在运行中（防重入）"""
    return await get_status(group_id) == DiscussStatus.RUNNING