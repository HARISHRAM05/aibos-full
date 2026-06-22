from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from data.database import get_db
from shared.schemas.base import APIEnvelope

router = APIRouter()

@router.get("")
async def get_memories(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    from data.models.memory import Memory
    result = await db.execute(select(Memory).where(Memory.tenant_id == x_tenant_id).limit(20))
    memories = result.scalars().all()
    return APIEnvelope.ok({"memories": [{"id": m.id, "tier": m.tier, "content": m.content[:200], "score": m.relevance_score, "approved": m.human_approved} for m in memories]})
