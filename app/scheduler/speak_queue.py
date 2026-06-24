"""发言队列与分布式锁管理"""
import json
from uuid import uuid4

from loguru import logger

from app.utils.redis_client import redis_get, redis_delete, get_redis


SPEAK_LOCK_PREFIX = "speak_lock"
CONTEXT_KEY_PREFIX = "discuss_context"

# 上下文最大长度（滑动窗口）
MAX_CONTEXT_LEN = 200

# Lua 脚本：原子追加消息到上下文（带滑动窗口限制）
_APPEND_LUA = """
local ctx = redis.call('GET', KEYS[1])
local data = {}
if ctx then
    data = cjson.decode(ctx)
end
table.insert(data, ARGV[1])
while #data > tonumber(ARGV[2]) do
    table.remove(data, 1)
end
redis.call('SET', KEYS[1], cjson.encode(data))
return #data
"""

# Lua 脚本：校验锁持有者后再删除（避免误删他人持有的锁）
_RELEASE_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('DEL', KEYS[1])
end
return 0
"""


def _lock_key(group_id: str) -> str:
    return f"{SPEAK_LOCK_PREFIX}:{group_id}"


def _context_key(group_id: str) -> str:
    return f"{CONTEXT_KEY_PREFIX}:{group_id}"


async def acquire_speak_lock(group_id: str, timeout: int = 300) -> str | None:
    """
    获取分布式发言锁

    Args:
        group_id: 群组 ID
        timeout: 锁超时时间（秒），默认 300

    Returns:
        成功获取锁时返回 lock_value（用于释放时校验），失败返回 None
    """
    lock_value = uuid4().hex
    # 使用 SET NX EX 实现分布式锁
    r = get_redis()
    acquired = await r.set(_lock_key(group_id), lock_value, nx=True, ex=timeout)
    if acquired:
        logger.debug(f"发言锁获取成功: group={group_id}")
        return lock_value
    return None


async def release_speak_lock(group_id: str, lock_value: str) -> None:
    """释放发言锁（校验持有者，避免误删）"""
    r = get_redis()
    await r.eval(_RELEASE_LUA, 1, _lock_key(group_id), lock_value)
    logger.debug(f"发言锁释放: group={group_id}")


async def get_discuss_context(group_id: str) -> list[dict]:
    """获取群组研讨上下文（对话历史）"""
    value = await redis_get(_context_key(group_id))
    if value:
        return json.loads(value)
    return []


async def append_to_context(group_id: str, message: dict) -> None:
    """追加消息到研讨上下文（原子操作，带滑动窗口限制）"""
    r = get_redis()
    message_json = json.dumps(message, ensure_ascii=False)
    await r.eval(_APPEND_LUA, 1, _context_key(group_id), message_json, MAX_CONTEXT_LEN)


async def clear_context(group_id: str) -> None:
    """清除研讨上下文"""
    await redis_delete(_context_key(group_id))
