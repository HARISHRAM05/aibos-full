from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from data.database import get_db
from data.models.campaign import Campaign
from shared.schemas.base import APIEnvelope
import uuid

router = APIRouter()

class CampaignCreate(BaseModel):
    name: str
    industry: str
    location: str
    goal_leads: int = 50

@router.get("")
async def list_campaigns(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Campaign).where(Campaign.tenant_id == x_tenant_id))
    campaigns = result.scalars().all()
    return APIEnvelope.ok({"campaigns": [{"id": c.id, "name": c.name, "industry": c.industry, "location": c.location, "goal_leads": c.goal_leads, "leads_generated": c.leads_generated, "emails_sent": c.emails_sent, "reply_rate": c.reply_rate, "deals_closed": c.deals_closed, "status": c.status, "created_at": str(c.created_at)} for c in campaigns]})

@router.post("")
async def create_campaign(data: CampaignCreate, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    campaign = Campaign(id=str(uuid.uuid4()), tenant_id=x_tenant_id, name=data.name, industry=data.industry, location=data.location, goal_leads=data.goal_leads, status="active")
    db.add(campaign)
    await db.flush()
    return APIEnvelope.ok({"id": campaign.id, "name": campaign.name, "status": "created"})

@router.patch("/{campaign_id}")
async def update_campaign(campaign_id: str, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    return APIEnvelope.ok({"id": campaign_id, "status": "updated"})

@router.delete("/{campaign_id}")
async def delete_campaign(campaign_id: str, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    from sqlalchemy import delete
    await db.execute(delete(Campaign).where(Campaign.id == campaign_id).where(Campaign.tenant_id == x_tenant_id))
    return APIEnvelope.ok({"deleted": True})
