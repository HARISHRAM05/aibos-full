import asyncio, json
from infrastructure.task_queue.queue import task_queue
from observability.logging.logger import get_logger
logger = get_logger(__name__)

AGENT_MAP = {
    "research": "services.research.agent",
    "marketing": "services.marketing.agent",
    "sales": "services.sales.agent",
    "crm": "services.crm.agent",
    "finance": "services.finance.agent",
    "hr": "services.hr.agent",
    "analytics": "services.analytics.agent",
    "operations": "services.crm.agent",
}

class Worker:
    def __init__(self, worker_id: str = "worker-1", worker_type: str = "cpu"):
        self.worker_id = worker_id
        self.worker_type = worker_type
        self.running = False
        self.retry_delays = [1, 2, 4, 8, 16]

    async def start(self):
        self.running = True
        await task_queue.create_group()
        logger.info(f"Worker {self.worker_id} ({self.worker_type}) started")
        while self.running:
            await self._process_batch()
            await asyncio.sleep(0.5)

    async def stop(self):
        self.running = False

    async def _process_batch(self):
        tasks = await task_queue.pop(consumer=self.worker_id)
        for task_data in tasks:
            msg_id = task_data.pop("_msg_id", None)
            try:
                await self._execute(task_data)
                if msg_id:
                    await task_queue.ack(msg_id)
            except Exception as e:
                logger.error(f"Task failed: {e}")
                await self._handle_retry(task_data, str(e), msg_id)

    async def _execute(self, task_data: dict):
        agent_module = AGENT_MAP.get(task_data.get("department", ""), AGENT_MAP["crm"])
        try:
            import importlib
            mod = importlib.import_module(agent_module)
            agent = mod.agent
            return await asyncio.wait_for(agent.execute(task_data), timeout=task_data.get("timeout_seconds", 300))
        except Exception as e:
            raise

    async def _handle_retry(self, task_data: dict, error: str, msg_id: str):
        retries = task_data.get("retry_count", 3)
        if retries > 0:
            task_data["retry_count"] = retries - 1
            await task_queue.push(task_data)
            logger.warning(f"Retrying {task_data.get('task_id')} — {retries-1} retries left")
        else:
            logger.error(f"Task {task_data.get('task_id')} → DLQ: {error}")
            await self._send_to_dlq(task_data, error)
        if msg_id:
            await task_queue.ack(msg_id)

    async def _send_to_dlq(self, task_data: dict, error: str):
        import redis.asyncio as redis_client
        from configs.env.settings import settings
        r = await redis_client.from_url(settings.REDIS_URL)
        await r.lpush("aibos:dlq", json.dumps({"task": task_data, "error": error}))
        await r.aclose()

class WorkerPool:
    def __init__(self, cpu_workers: int = 4, io_workers: int = 4, gpu_workers: int = 1):
        self.workers = (
            [Worker(f"cpu-{i}", "cpu") for i in range(cpu_workers)] +
            [Worker(f"io-{i}", "io") for i in range(io_workers)] +
            [Worker(f"gpu-{i}", "gpu") for i in range(gpu_workers)]
        )

    async def start_all(self):
        await asyncio.gather(*[w.start() for w in self.workers])

    async def stop_all(self):
        await asyncio.gather(*[w.stop() for w in self.workers])
