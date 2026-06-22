from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession
from data.database import get_db
from shared.schemas.base import APIEnvelope
from data.repositories.audit_repo import audit_repo

router = APIRouter()

@router.get("")
async def get_audit_log(x_tenant_id: str = Header(...), skip: int = Query(0), limit: int = Query(50), db: AsyncSession = Depends(get_db)):
    logs = await audit_repo.list_by_tenant(db, x_tenant_id, skip=skip, limit=limit)
    return APIEnvelope.ok({"logs": [{"id": l.id, "actor_type": l.actor_type, "actor_id": l.actor_id, "action": l.action, "entity_type": l.entity_type, "entity_id": l.entity_id, "created_at": str(l.created_at)} for l in logs]})
