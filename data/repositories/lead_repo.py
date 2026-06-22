from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from data.models.lead import Lead
import uuid

class LeadRepository:
    async def create(self, db: AsyncSession, data: dict) -> Lead:
        lead = Lead(id=str(uuid.uuid4()), **{k: v for k, v in data.items() if k in Lead.__table__.columns.keys()})
        db.add(lead)
        await db.flush()
        return lead

    async def create_bulk(self, db: AsyncSession, leads: list) -> list:
        created = []
        for l in leads:
            created.append(await self.create(db, l))
        return created

    async def list_by_tenant(self, db: AsyncSession, tenant_id: str, skip: int = 0, limit: int = 50):
        result = await db.execute(
            select(Lead)
            .where(Lead.tenant_id == tenant_id)
            .order_by(Lead.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def count_by_tenant(self, db: AsyncSession, tenant_id: str) -> int:
        result = await db.execute(
            select(func.count(Lead.id)).where(Lead.tenant_id == tenant_id)
        )
        return result.scalar() or 0

    async def get(self, db: AsyncSession, lead_id: str, tenant_id: str):
        result = await db.execute(
            select(Lead).where(Lead.id == lead_id).where(Lead.tenant_id == tenant_id)
        )
        return result.scalar_one_or_none()

    async def update(self, db: AsyncSession, lead_id: str, **kwargs):
        await db.execute(update(Lead).where(Lead.id == lead_id).values(**kwargs))

lead_repo = LeadRepository()