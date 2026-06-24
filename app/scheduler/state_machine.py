"""研讨状态机 - 管理群组研讨 IDLE / RUNNING / FINISHED 三态"""
from enum import Enum
from loguru import logger

from app.utils.redis_client import redis_get, redis_set, redis_delete, get_redis


class DiscussStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    FINISHED = "finished"


STATUS_KEY_PREFIX = "discuss_status"
STATUS_TTL = 3600  # 状态 key TTL（秒），防止进程崩溃后状态永久停留

# Lua 脚本：CAS 原子状态转换
_TRANSITION_LUA = """
local current = redis.call('GET', KEYS[1])
local expected = ARGV[1]
local new_val = ARGV[2]
if current == expected or (not current and expected == '') then
    if new_val == 'idle' then
        redis.call('DEL', KEYS[1])
    else
        redis.call('SET', KEYS[1], new_val, 'EX', ARGV[3])
    end
    return 1
end
return 0
"""


def _status_key(group_id: str) -> str:
    return f"{STATUS_KEY_PREFIX}:{group_id}"


async def get_status(group_id: str) -> DiscussStatus:
    """查询当前研讨状态"""
    value = await redis_get(_status_key(group_id))
    if value:
        try:
            return DiscussStatus(value)
        except ValueError:
            logger.warning(f"研讨状态值非法: group={group_id}, value={value}, 重置为 IDLE")
            return DiscussStatus.IDLE
    return DiscussStatus.IDLE


async def transition(group_id: str, new_status: DiscussStatus) -> bool:
    """
    原子状态转换（CAS）

    Args:
        group_id: 群组 ID
        new_status: 目标状态

    Returns:
        True 表示转换成功，False 表示状态不匹配（已有其他状态）
    """
    current = await get_status(group_id)
    logger.info(f"研讨状态转换: group={group_id}, {current.value} -> {new_status.value}")

    r = get_redis()
    result = await r.eval(
        _TRANSITION_LUA, 1,
        _status_key(group_id),
        current.value,
        new_status.value,
        str(STATUS_TTL),
    )
    return bool(result)


async def is_running(group_id: str) -> bool:
    """检查是否正在运行中（防重入）"""
    return await get_status(group_id) == DiscussStatus.RUNNING
