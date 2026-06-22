"""
Error Recovery — Task retry and crash resume logic.
If a worker dies mid-command, this picks up where it left off.
Implements: PENDING → EXECUTING → COMPLETED/FAILED with retry.
"""
import asyncio
from observability.logging.logger import get_logger
logger = get_logger(__name__)

MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 5

class ErrorRecovery:
    async def recover_incomplete_commands(self, tenant_id: str, db):
        """
        On startup — find commands that were interrupted and resume them.
        Called by worker_manager on startup.
        """
        try:
            from sqlalchemy import select
            from data.models.task import Task
            # Find tasks stuck in 'queued' or 'executing' state
            result = await db.execute(
                select(Task)
                .where(Task.tenant_id == tenant_id)
                .where(Task.status.in_(["queued", "executing"]))
                .where(Task.retry_count < MAX_RETRIES)
            )
            stuck_tasks = result.scalars().all()

            if stuck_tasks:
                logger.info(f"ErrorRecovery: Found {len(stuck_tasks)} stuck tasks for tenant {tenant_id}")
                for task in stuck_tasks:
                    await self._mark_for_retry(task, db)
                await db.commit()

            return len(stuck_tasks)
        except Exception as e:
            logger.error(f"ErrorRecovery.recover error: {e}")
            return 0

    async def _mark_for_retry(self, task, db):
        """Mark a stuck task for retry."""
        from sqlalchemy import update
        from data.models.task import Task
        await db.execute(
            update(Task)
            .where(Task.id == task.id)
            .values(
                status="queued",
                retry_count=task.retry_count + 1,
                error=f"Recovered from interrupted state (attempt {task.retry_count + 1})"
            )
        )
        logger.info(f"ErrorRecovery: Marked task {task.task_id} for retry (attempt {task.retry_count + 1})")

    async def handle_task_failure(self, task_id: str, error: str, db) -> dict:
        """Handle a failed task — retry or mark as permanently failed."""
        try:
            from sqlalchemy import select, update
            from data.models.task import Task
            result = await db.execute(select(Task).where(Task.id == task_id))
            task = result.scalar_one_or_none()

            if not task:
                return {"action": "skip", "reason": "Task not found"}

            if task.retry_count < MAX_RETRIES:
                await db.execute(
                    update(Task).where(Task.id == task_id).values(
                        status="queued",
                        retry_count=task.retry_count + 1,
                        error=f"Retry {task.retry_count + 1}/{MAX_RETRIES}: {error[:200]}"
                    )
                )
                await db.commit()
                logger.info(f"ErrorRecovery: Retrying task {task.task_id} (attempt {task.retry_count + 1}/{MAX_RETRIES})")
                await asyncio.sleep(RETRY_DELAY_SECONDS * task.retry_count)
                return {"action": "retry", "attempt": task.retry_count + 1}
            else:
                await db.execute(
                    update(Task).where(Task.id == task_id).values(
                        status="failed",
                        error=f"Failed after {MAX_RETRIES} retries: {error[:200]}"
                    )
                )
                await db.commit()
                logger.error(f"ErrorRecovery: Task {task.task_id} permanently failed after {MAX_RETRIES} retries")
                return {"action": "failed", "reason": f"Max retries ({MAX_RETRIES}) exceeded"}
        except Exception as e:
            logger.error(f"ErrorRecovery.handle_failure error: {e}")
            return {"action": "skip", "reason": str(e)}

    async def rollback_command(self, command_id: str, tenant_id: str, db):
        """
        Rollback all completed tasks for a failed command.
        Marks command as rolled_back and logs the rollback.
        """
        try:
            from sqlalchemy import select, update
            from data.models.task import Task
            from data.models.command import Command

            result = await db.execute(
                select(Task)
                .where(Task.command_id == command_id)
                .where(Task.status == "completed")
            )
            completed_tasks = result.scalars().all()

            for task in completed_tasks:
                await db.execute(
                    update(Task).where(Task.id == task.id).values(status="rolled_back")
                )
                logger.info(f"ErrorRecovery: Rolled back task {task.task_id}")

            await db.execute(
                update(Command).where(Command.id == command_id).values(status="rolled_back")
            )
            await db.commit()
            logger.info(f"ErrorRecovery: Command {command_id} rolled back — {len(completed_tasks)} tasks reversed")
            return {"rolled_back": len(completed_tasks)}
        except Exception as e:
            logger.error(f"ErrorRecovery.rollback error: {e}")
            return {"rolled_back": 0}

error_recovery = ErrorRecovery()