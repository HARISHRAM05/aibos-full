from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from data.models.command import Command
import uuid

class CommandRepository:
    async def create(self, db: AsyncSession, tenant_id: str, user_id: str, raw_input: str, priority: str = "medium") -> Command:
        cmd = Command(id=str(uuid.uuid4()), tenant_id=tenant_id, user_id=user_id, raw_input=raw_input, priority=priority, status="received")
        db.add(cmd)
        await db.flush()
        return cmd

    async def update_status(self, db: AsyncSession, command_id: str, status: str, ucl_payload: dict = None):
        from sqlalchemy import update
        values = {"status": status}
        if ucl_payload:
            values["ucl_payload"] = ucl_payload
        await db.execute(update(Command).where(Command.id == command_id).values(**values))

    async def get(self, db: AsyncSession, command_id: str, tenant_id: str) -> Command:
        result = await db.execute(select(Command).where(Command.id == command_id).where(Command.tenant_id == tenant_id))
        return result.scalar_one_or_none()

    async def list_by_tenant(self, db: AsyncSession, tenant_id: str, skip: int = 0, limit: int = 20):
        result = await db.execute(select(Command).where(Command.tenant_id == tenant_id).offset(skip).limit(limit))
        return result.scalars().all()

command_repo = CommandRepository()
