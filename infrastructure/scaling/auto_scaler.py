"""
Auto Scaler — monitors Redis queue depth and scales workers up/down automatically.
Scaling rules:
- Queue depth > 10 tasks → scale up (add workers)
- Queue depth < 2 tasks for 60s → scale down (remove workers)
- Min workers: 2, Max workers: 10
"""
import asyncio
from observability.logging.logger import get_logger

logger = get_logger(__name__)

MIN_WORKERS = 2
MAX_WORKERS = 10
SCALE_UP_THRESHOLD = 10    # queue depth to trigger scale up
SCALE_DOWN_THRESHOLD = 2   # queue depth to trigger scale down
SCALE_DOWN_DELAY = 60      # seconds before scaling down
CHECK_INTERVAL = 10        # seconds between checks

class AutoScaler:
    def __init__(self, worker_manager):
        self.worker_manager = worker_manager
        self.running = False
        self.current_workers = 3
        self.low_load_since = None
        self._task = None

    async def start(self):
        self.running = True
        self._task = asyncio.create_task(self._scaling_loop())
        logger.info(f"🔧 AutoScaler started — min={MIN_WORKERS} max={MAX_WORKERS} workers")

    async def stop(self):
        self.running = False
        if self._task:
            self._task.cancel()
        logger.info("AutoScaler stopped")

    async def _scaling_loop(self):
        while self.running:
            try:
                await self._check_and_scale()
            except Exception as e:
                logger.error(f"AutoScaler error: {e}")
            await asyncio.sleep(CHECK_INTERVAL)

    async def _get_queue_depth(self) -> int:
        try:
            import redis.asyncio as redis_client
            from configs.env.settings import settings
            r = await redis_client.from_url(settings.REDIS_URL)
            depth = await r.xlen(settings.REDIS_STREAM_NAME)
            await r.aclose()
            return int(depth)
        except Exception as e:
            logger.error(f"Failed to get queue depth: {e}")
            return 0

    async def _check_and_scale(self):
        depth = await self._get_queue_depth()
        import datetime
        now = datetime.datetime.now()

        logger.debug(f"AutoScaler check: queue_depth={depth} workers={self.current_workers}")

        # Scale UP — queue is building up
        if depth > SCALE_UP_THRESHOLD and self.current_workers < MAX_WORKERS:
            new_count = min(self.current_workers + 2, MAX_WORKERS)
            await self._scale_to(new_count, reason=f"queue depth {depth} > {SCALE_UP_THRESHOLD}")
            self.low_load_since = None

        # Track low load for scale down
        elif depth < SCALE_DOWN_THRESHOLD:
            if self.low_load_since is None:
                self.low_load_since = now
            elif (now - self.low_load_since).seconds > SCALE_DOWN_DELAY:
                if self.current_workers > MIN_WORKERS:
                    new_count = max(self.current_workers - 1, MIN_WORKERS)
                    await self._scale_to(new_count, reason=f"queue depth {depth} < {SCALE_DOWN_THRESHOLD} for {SCALE_DOWN_DELAY}s")
                self.low_load_since = None
        else:
            self.low_load_since = None

    async def _scale_to(self, new_count: int, reason: str = ""):
        if new_count == self.current_workers:
            return

        direction = "UP ↑" if new_count > self.current_workers else "DOWN ↓"
        logger.info(f"AutoScaler scaling {direction}: {self.current_workers} → {new_count} workers ({reason})")

        if new_count > self.current_workers:
            # Add workers
            for i in range(self.current_workers + 1, new_count + 1):
                task = asyncio.create_task(
                    self.worker_manager._worker_loop(f"worker-{i}")
                )
                self.worker_manager.tasks.append(task)
        else:
            # Remove workers — cancel the last ones
            workers_to_remove = self.current_workers - new_count
            for _ in range(workers_to_remove):
                if self.worker_manager.tasks:
                    task = self.worker_manager.tasks.pop()
                    task.cancel()

        self.current_workers = new_count
        logger.info(f"✅ AutoScaler: now running {self.current_workers} workers")

    def get_status(self) -> dict:
        return {
            "current_workers": self.current_workers,
            "min_workers": MIN_WORKERS,
            "max_workers": MAX_WORKERS,
            "scale_up_threshold": SCALE_UP_THRESHOLD,
            "scale_down_threshold": SCALE_DOWN_THRESHOLD,
            "running": self.running,
        }

auto_scaler = None

def get_auto_scaler(worker_manager=None):
    global auto_scaler
    if auto_scaler is None and worker_manager:
        auto_scaler = AutoScaler(worker_manager)
    return auto_scaler
