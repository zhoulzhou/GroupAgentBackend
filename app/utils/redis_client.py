"""Redis 异步客户端封装"""
import json
from typing import AsyncIterator, Any

import redis.asyncio as aioredis
from loguru import logger

from app.config import settings

# Redis 连接池
_redis: aioredis.Redis | None = None
_pubsub: aioredis.client.PubSub | None = None


async def init_redis() -> None:
    """初始化 Redis 连接池"""
    global _redis
    _redis = aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )
    # 测试连接
    await _redis.ping()
    logger.info("Redis 连接成功")


async def close_redis() -> None:
    """关闭 Redis 连接"""
    global _redis
    if _redis:
        await _redis.close()
        _redis = None
        logger.info("Redis 连接已关闭")


def get_redis() -> aioredis.Redis:
    """获取 Redis 客户端"""
    if _redis is None:
        raise RuntimeError("Redis 未初始化，请先调用 init_redis()")
    return _redis


async def publish(channel: str, message: dict | str) -> int:
    """发布消息到指定频道"""
    r = get_redis()
    if isinstance(message, dict):
        message = json.dumps(message, ensure_ascii=False)
    return await r.publish(channel, message)


async def subscribe(channel: str) -> AsyncIterator[dict]:
    """异步订阅频道，返回消息生成器"""
    r = get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe(channel)
    logger.info(f"Redis 订阅频道: {channel}")

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    yield data
                except json.JSONDecodeError:
                    yield {"raw": message["data"]}
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.close()


# 研讨任务队列
async def push_discuss_task(group_id: str, topic: str) -> None:
    """推送研讨任务到队列"""
    r = get_redis()
    task = json.dumps({"group_id": group_id, "topic": topic}, ensure_ascii=False)
    await r.lpush("discuss_task_queue", task)
    logger.info(f"研讨任务已入队: group={group_id}, topic={topic}")


async def pop_discuss_task(timeout: int = 0) -> dict | None:
    """阻塞式弹出研讨任务"""
    r = get_redis()
    result = await r.brpop("discuss_task_queue", timeout=timeout)
    if result:
        _, task_json = result
        return json.loads(task_json)
    return None


# 键值操作
async def redis_set(key: str, value: Any, expire: int | None = None) -> None:
    """设置键值"""
    r = get_redis()
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    await r.set(key, value, ex=expire)


async def redis_get(key: str) -> str | None:
    """获取键值"""
    r = get_redis()
    return await r.get(key)


async def redis_delete(key: str) -> None:
    """删除键"""
    r = get_redis()
    await r.delete(key)