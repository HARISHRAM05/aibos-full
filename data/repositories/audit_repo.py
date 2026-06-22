from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from data.models.audit_log import AuditLog
import uuid

class AuditRepository:
    async def log(self, db: AsyncSession, tenant_id: str, actor_type: str, actor_id: str, action: str, entity_type: str, entity_id: str, before=None, after=None, ip=None):
        entry = AuditLog(id=str(uuid.uuid4()), tenant_id=tenant_id, actor_type=actor_type, actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, before_state=before, after_state=after, ip_address=ip)
        db.add(entry)
        await db.flush()

    async def list_by_tenant(self, db: AsyncSession, tenant_id: str, skip: int = 0, limit: int = 50):
        result = await db.execute(select(AuditLog).where(AuditLog.tenant_id == tenant_id).order_by(AuditLog.created_at.desc()).offset(skip).limit(limit))
        return result.scalars().all()

audit_repo = AuditRepository()
