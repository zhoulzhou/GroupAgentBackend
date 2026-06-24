"""Agent 调度引擎主进程 - 独立异步进程，管理研讨完整生命周期"""
import asyncio
import time

import httpx
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import settings
from app.scheduler.state_machine import DiscussStatus, get_status, transition, is_running
from app.scheduler.speak_queue import (
    acquire_speak_lock, release_speak_lock,
    get_discuss_context, append_to_context, clear_context,
)
from app.utils.redis_client import init_redis, close_redis, publish, pop_discuss_task, get_redis
from app.agent_runtime.agent_base import AgentBase
from app.agent_runtime.llm_adapter import LLMAdapter

# 保存运行中的研讨任务强引用，防止被 GC 回收
_running_tasks: set[asyncio.Task] = set()


async def _call_llm_with_retry(adapter: LLMAdapter, system_prompt: str, messages: list) -> dict:
    """带指数退避重试的 LLM 调用（仅重试网络/超时异常）"""
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPStatusError, ConnectionError)),
        reraise=True,
    )
    async def _call():
        return await adapter.chat(system_prompt=system_prompt, messages=messages)
    return await _call()


async def broadcast_discuss_notice(group_id: str, status: str, current_agent_name: str = "", round_num: int = 0) -> None:
    """广播研讨状态通知"""
    notice = {
        "type": "discuss_notice",
        "data": {
            "status": status,
            "current_agent_name": current_agent_name,
            "round": round_num,
        },
    }
    await publish(f"im_group_broadcast:{group_id}", notice)


async def broadcast_agent_message(group_id: str, agent_config: dict, content: str) -> dict:
    """广播 Agent 发言消息"""
    msg_id = f"agent-{agent_config['agent_id']}-{int(time.time() * 1000)}"
    timestamp = int(time.time() * 1000)

    message = {
        "msg_id": msg_id,
        "group_id": group_id,
        "sender": {
            "uid": agent_config["agent_id"],
            "name": agent_config["name"],
            "type": "agent",
            "agent_id": agent_config["agent_id"],
        },
        "content": content,
        "attachments": [],
        "timestamp": timestamp,
        "meta": {"is_discuss_command": False},
    }

    # 持久化消息
    from app.services.message_service import save_message
    from app.schemas.message import ChatMessageOut, SenderInfo, MessageMeta
    msg_obj = ChatMessageOut(
        msg_id=msg_id,
        group_id=group_id,
        sender=SenderInfo(
            uid=agent_config["agent_id"],
            name=agent_config["name"],
            type="agent",
            agent_id=agent_config["agent_id"],
        ),
        content=content,
        attachments=[],
        timestamp=timestamp,
        meta=MessageMeta(is_discuss_command=False),
    )
    await save_message(msg_obj)

    # 广播
    broadcast_data = {"type": "chat", "data": message}
    await publish(f"im_group_broadcast:{group_id}", broadcast_data)

    # 追加到上下文
    await append_to_context(group_id, {"role": "assistant", "name": agent_config["name"], "content": content})

    return message

async def run_discuss(group_id: str, topic: str) -> None:
    """执行研讨流程"""
    logger.info(f"研讨开始: group={group_id}, topic={topic}")

    # 防重入检查
    if await is_running(group_id):
        logger.warning(f"群组 {group_id} 正在研讨中，忽略重复任务")
        return

    # 记录研讨开始时间
    start_time = int(time.time() * 1000)

    # 获取启用的 Agent 列表
    from app.services.agent_service import get_group_bindings
    from app.dependencies import async_session_factory
    async with async_session_factory() as db:
        agents = await get_group_bindings(db, group_id)
        # 只取启用的
        enabled_agents = [a for a in agents if a.status]
        if not enabled_agents:
            logger.warning(f"群组 {group_id} 没有启用的 Agent，终止研讨")
            return

        agent_configs = []
        for a in enabled_agents:
            agent_configs.append({
                "agent_id": a.agent_id,
                "name": a.name,
                "system_prompt": a.system_prompt,
                "llm_provider": a.llm_provider,
                "llm_model": a.llm_model,
                "llm_api_key": a.llm_api_key,
                "enable_web_search": a.enable_web_search,
            })

    # 设置状态为 RUNNING
    await transition(group_id, DiscussStatus.RUNNING)

    # 将话题加入上下文
    await append_to_context(group_id, {"role": "user", "name": "用户", "content": f"开始讨论：{topic}"})

    max_rounds = settings.DISCUSS_MAX_ROUNDS
    lock_timeout = settings.SPEAK_LOCK_TIMEOUT

    try:
        # 执行多轮讨论
        for round_num in range(1, max_rounds + 1):
            logger.info(f"第 {round_num} 轮讨论开始: group={group_id}")

            await broadcast_discuss_notice(group_id, "running", "", round_num)

            for agent_cfg in agent_configs:
                # 获取发言锁
                await broadcast_discuss_notice(group_id, "running", agent_cfg["name"], round_num)

                lock_value = await acquire_speak_lock(group_id, lock_timeout)
                if not lock_value:
                    logger.warning(f"获取发言锁超时: group={group_id}, agent={agent_cfg['name']}")
                    continue

                try:
                    # 构建上下文
                    context = await get_discuss_context(group_id)
                    history_messages = []
                    for ctx_msg in context:
                        role = ctx_msg.get("role", "user")
                        name = ctx_msg.get("name", "")
                        content = ctx_msg.get("content", "")
                        history_messages.append({
                            "role": role,
                            "content": f"[{name}]: {content}" if role == "assistant" else content,
                        })

                    # 调用 LLM
                    adapter = LLMAdapter(
                        model_provider=agent_cfg["llm_provider"],
                        model_name=agent_cfg["llm_model"],
                        api_key=agent_cfg["llm_api_key"],
                    )

                    result = await _call_llm_with_retry(
                        adapter=adapter,
                        system_prompt=agent_cfg["system_prompt"],
                        messages=history_messages,
                    )

                    content = result.get("content", "")
                    logger.info(f"Agent [{agent_cfg['name']}] 发言: {content[:100]}...")

                    # 广播发言
                    await broadcast_agent_message(group_id, agent_cfg, content)

                    # 发言间隔
                    await asyncio.sleep(2)

                except Exception as e:
                    logger.error(f"Agent [{agent_cfg['name']}] 发言失败: {e}")
                    continue
                finally:
                    await release_speak_lock(group_id, lock_value)
        # 最后汇总
        await broadcast_discuss_notice(group_id, "running", "汇总中", max_rounds + 1)

        if agent_configs:
            last_agent = agent_configs[-1]
            lock_value = await acquire_speak_lock(group_id, lock_timeout)
            if lock_value:
                try:
                    context = await get_discuss_context(group_id)
                    history_messages = []
                    for ctx_msg in context:
                        role = ctx_msg.get("role", "user")
                        name = ctx_msg.get("name", "")
                        content = ctx_msg.get("content", "")
                        history_messages.append({
                            "role": role,
                            "content": f"[{name}]: {content}" if role == "assistant" else content,
                        })

                    # 使用专门的汇总模板，不拼接 system_prompt
                    context_text = "\n".join(
                        f"[{ctx.get('name', '')}]: {ctx.get('content', '')}" for ctx in context
                    )
                    summary_prompt = f"请基于以下讨论内容生成一份简洁的研讨总结，提炼关键观点和结论：\n\n{context_text}"

                    adapter = LLMAdapter(
                        model_provider=last_agent["llm_provider"],
                        model_name=last_agent["llm_model"],
                        api_key=last_agent["llm_api_key"],
                    )

                    result = await _call_llm_with_retry(
                        adapter=adapter,
                        system_prompt=summary_prompt,
                        messages=history_messages,
                    )

                    summary = result.get("content", "")
                    await broadcast_agent_message(group_id, last_agent, f"【讨论总结】\n\n{summary}")

                    # 归档记录
                    await save_discuss_record(group_id, topic, agent_configs, summary, start_time)

                except Exception as e:
                    logger.error(f"汇总失败: {e}")
                finally:
                    await release_speak_lock(group_id, lock_value)

    finally:
        # 设置状态为 FINISHED
        await transition(group_id, DiscussStatus.FINISHED)
        await broadcast_discuss_notice(group_id, "finished")
        await clear_context(group_id)
        logger.info(f"研讨结束: group={group_id}")


async def save_discuss_record(group_id: str, topic: str, agent_configs: list[dict], summary: str, start_time: int) -> None:
    """保存研讨归档记录"""
    import uuid
    import time as time_mod

    from app.dependencies import async_session_factory
    from app.models.discuss_record import DiscussRecord
    from app.scheduler.speak_queue import get_discuss_context

    context = await get_discuss_context(group_id)
    agent_list = [a["name"] for a in agent_configs]

    record_id = str(uuid.uuid4())
    now = int(time_mod.time() * 1000)

    async with async_session_factory() as db:
        record = DiscussRecord(
            record_id=record_id,
            group_id=group_id,
            topic=topic,
            agent_list=agent_list,
            full_chat=context,
            summary=summary,
            start_time=start_time,
            end_time=now,
        )
        db.add(record)
        await db.commit()
        logger.info(f"研讨记录已归档: record_id={record_id}")


async def main():
    """调度器主循环"""
    logger.info("Agent 调度引擎启动中...")

    # 初始化 Redis
    await init_redis()

    logger.info("Agent 调度引擎已就绪，等待研讨任务...")

    try:
        while True:
            # 阻塞式等待研讨任务
            task = await pop_discuss_task(timeout=5)
            if task:
                group_id = task.get("group_id")
                topic = task.get("topic", "")
                logger.info(f"收到研讨任务: group={group_id}, topic={topic}")

                # 在独立 task 中执行研讨，不阻塞主循环
                discuss_task = asyncio.create_task(run_discuss(group_id, topic))
                _running_tasks.add(discuss_task)
                discuss_task.add_done_callback(_running_tasks.discard)

    except asyncio.CancelledError:
        logger.info("调度引擎收到取消信号")
    except Exception as e:
        logger.error(f"调度引擎异常: {e}", exc_info=True)
    finally:
        await close_redis()
        logger.info("Agent 调度引擎已关闭")


if __name__ == "__main__":
    asyncio.run(main())