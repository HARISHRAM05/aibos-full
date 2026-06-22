import asyncio
from observability.logging.logger import get_logger
logger = get_logger(__name__)

class WorkflowEngine:
    def build_dag(self, tasks: list) -> list:
        """Build topological execution order from task dependencies."""
        task_map = {t["task_id"]: t for t in tasks}
        completed = set()
        levels = []
        remaining = list(tasks)
        while remaining:
            ready = [t for t in remaining if all(d in completed for d in t.get("depends_on", []))]
            if not ready:
                levels.append(remaining)
                break
            levels.append(ready)
            for t in ready:
                completed.add(t["task_id"])
                remaining.remove(t)
        return levels

    async def execute_dag(self, tasks: list, context: dict) -> dict:
        levels = self.build_dag(tasks)
        results = {}
        for level in levels:
            level_results = await asyncio.gather(*[self._run_task(t, results) for t in level], return_exceptions=True)
            for task, result in zip(level, level_results):
                results[task["task_id"]] = result if not isinstance(result, Exception) else {"error": str(result)}
        return results

    async def _run_task(self, task: dict, prev_results: dict) -> dict:
        from infrastructure.task_queue.queue import task_queue
        task["dependency_outputs"] = {d: prev_results.get(d, {}) for d in task.get("depends_on", [])}
        await task_queue.push(task)
        return {"status": "queued", "task_id": task["task_id"]}

workflow_engine = WorkflowEngine()
