from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession
from data.database import get_db
from shared.schemas.base import APIEnvelope
from data.repositories.lead_repo import lead_repo
from shared.schemas.lead import LeadCreate, LeadUpdate

router = APIRouter()

@router.get("")
async def list_leads(x_tenant_id: str = Header(...), page: int = Query(1, ge=1), page_size: int = Query(20), db: AsyncSession = Depends(get_db)):
    leads = await lead_repo.list_by_tenant(db, x_tenant_id, skip=(page-1)*page_size, limit=page_size)
    total = await lead_repo.count_by_tenant(db, x_tenant_id)
    return APIEnvelope.ok({
        "leads": [{
            "id": l.id,
            "company_name": l.company_name,
            "domain": l.domain,
            "industry": l.industry,
            "location": l.location,
            "contacts": l.contacts,
            "score": l.score,
            "score_label": l.score_label,
            "stage": l.stage,
            "deal_value": l.deal_value,
            "source": l.source,
            "created_at": str(l.created_at)
        } for l in leads],
        "page": page,
        "total": total
    })

@router.post("")
async def create_lead(data: LeadCreate, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    lead = await lead_repo.create(db, {**data.model_dump(), "tenant_id": x_tenant_id})
    return APIEnvelope.ok({"id": lead.id, "status": "created"})

@router.patch("/{lead_id}")
async def update_lead(lead_id: str, data: LeadUpdate, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    await lead_repo.update(db, lead_id, **{k: v for k, v in data.model_dump().items() if v is not None})
    return APIEnvelope.ok({"id": lead_id, "status": "updated"})