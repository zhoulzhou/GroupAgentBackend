"""发言队列与分布式锁管理"""
import time
from loguru import logger

from app.utils.redis_client import redis_get, redis_set, redis_delete


SPEAK_LOCK_PREFIX = "speak_lock"
CONTEXT_KEY_PREFIX = "discuss_context"


def _lock_key(group_id: str) -> str:
    return f"{SPEAK_LOCK_PREFIX}:{group_id}"


def _context_key(group_id: str) -> str:
    return f"{CONTEXT_KEY_PREFIX}:{group_id}"


async def acquire_speak_lock(group_id: str, timeout: int = 300) -> bool:
    """
    获取分布式发言锁

    Args:
        group_id: 群组 ID
        timeout: 锁超时时间（秒），默认 300

    Returns:
        是否成功获取锁
    """
    lock_value = str(int(time.time() * 1000))
    # 使用 SET NX EX 实现分布式锁
    from app.utils.redis_client import get_redis
    r = get_redis()
    acquired = await r.set(_lock_key(group_id), lock_value, nx=True, ex=timeout)
    if acquired:
        logger.debug(f"发言锁获取成功: group={group_id}")
    return bool(acquired)


async def release_speak_lock(group_id: str) -> None:
    """释放发言锁"""
    await redis_delete(_lock_key(group_id))
    logger.debug(f"发言锁释放: group={group_id}")


async def get_discuss_context(group_id: str) -> list[dict]:
    """获取群组研讨上下文（对话历史）"""
    import json
    value = await redis_get(_context_key(group_id))
    if value:
        return json.loads(value)
    return []


async def append_to_context(group_id: str, message: dict) -> None:
    """追加消息到研讨上下文"""
    import json
    context = await get_discuss_context(group_id)
    context.append(message)
    await redis_set(_context_key(group_id), json.dumps(context, ensure_ascii=False))


async def clear_context(group_id: str) -> None:
    """清除研讨上下文"""
    await redis_delete(_context_key(group_id))