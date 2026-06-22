import json
import redis.asyncio as redis
from configs.env.settings import settings
from observability.logging.logger import get_logger
logger = get_logger(__name__)

class TaskQueue:
    async def push(self, task_data: dict) -> str:
        r = await redis.from_url(settings.REDIS_URL)
        msg_id = await r.xadd(settings.REDIS_STREAM_NAME, {"data": json.dumps(task_data), "agent": task_data.get("assigned_agent",""), "priority": str(task_data.get("risk_score", 0))}, maxlen=10000)
        await r.aclose()
        logger.info(f"Task queued: {task_data.get('task_id')} → {msg_id}")
        return msg_id

    async def pop(self, consumer: str = "worker-1", group: str = "workers") -> list:
        r = await redis.from_url(settings.REDIS_URL)
        try:
            messages = await r.xreadgroup(groupname=group, consumername=consumer, streams={settings.REDIS_STREAM_NAME: ">"}, count=5, block=1000)
            tasks = []
            for stream, msgs in (messages or []):
                for msg_id, fields in msgs:
                    data = json.loads(fields["data"])
                    data["_msg_id"] = msg_id
                    tasks.append(data)
            return tasks
        except Exception as e:
            logger.error(f"Queue pop error: {e}")
            return []
        finally:
            await r.aclose()

    async def ack(self, msg_id: str, group: str = "workers"):
        r = await redis.from_url(settings.REDIS_URL)
        await r.xack(settings.REDIS_STREAM_NAME, group, msg_id)
        await r.aclose()

    async def create_group(self, group: str = "workers"):
        r = await redis.from_url(settings.REDIS_URL)
        try:
            await r.xgroup_create(settings.REDIS_STREAM_NAME, group, id="0", mkstream=True)
        except Exception:
            pass
        finally:
            await r.aclose()

    async def length(self) -> int:
        r = await redis.from_url(settings.REDIS_URL)
        l = await r.xlen(settings.REDIS_STREAM_NAME)
        await r.aclose()
        return l

task_queue = TaskQueue()
