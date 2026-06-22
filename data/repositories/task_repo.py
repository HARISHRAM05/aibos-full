from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from data.models.task import Task
import uuid

class TaskRepository:
    async def create_bulk(self, db: AsyncSession, command_id: str, tenant_id: str, tasks: list) -> list:
        created = []
        for t in tasks:
            task = Task(id=str(uuid.uuid4()), command_id=command_id, tenant_id=tenant_id, task_id=t["task_id"],
                        department=t["department"], action=t["action"], entity=t["entity"],
                        parameters=t.get("parameters",{}), workflow=t.get("workflow",""),
                        approval_required=t.get("approval_required",False), risk_score=t.get("risk_score",0),
                        assigned_agent=t.get("assigned_agent"), worker_type=t.get("worker_type","cpu"))
            db.add(task)
            created.append(task)
        await db.flush()
        return created

    async def update(self, db: AsyncSession, task_id: str, command_id: str, **kwargs):
        await db.execute(update(Task).where(Task.task_id == task_id).where(Task.command_id == command_id).values(**kwargs))

    async def get_pending_approval(self, db: AsyncSession, tenant_id: str):
        result = await db.execute(select(Task).where(Task.tenant_id == tenant_id).where(Task.status == "pending_approval"))
        return result.scalars().all()

task_repo = TaskRepository()
