from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from data.models.tenant import Tenant
import uuid

class TenantRepository:
    async def create(self, db: AsyncSession, name: str, plan: str = "free", config: dict = None) -> Tenant:
        t = Tenant(id=str(uuid.uuid4()), name=name, plan=plan, status="active", config=config or {"cost_budget_usd": 50.0, "cost_warn_pct": 80, "cost_block_on_exhaust": True})
        db.add(t)
        await db.flush()
        return t

    async def get(self, db: AsyncSession, tenant_id: str) -> Tenant:
        result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
        return result.scalar_one_or_none()

tenant_repo = TenantRepository()
