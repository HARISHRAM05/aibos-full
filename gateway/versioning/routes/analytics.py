from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from data.database import get_db
from shared.schemas.base import APIEnvelope
from data.models.command import Command
from data.models.lead import Lead
from data.models.llm_usage_log import LLMUsageLog
from datetime import datetime

router = APIRouter()

@router.get("/dashboard")
async def get_dashboard(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    cmd_count = await db.execute(select(func.count(Command.id)).where(Command.tenant_id == x_tenant_id))
    lead_count = await db.execute(select(func.count(Lead.id)).where(Lead.tenant_id == x_tenant_id))
    hot_count = await db.execute(select(func.count(Lead.id)).where(Lead.tenant_id == x_tenant_id).where(Lead.score_label == "HOT"))
    start = datetime(datetime.now().year, datetime.now().month, 1)
    cost = await db.execute(select(func.sum(LLMUsageLog.total_cost_usd)).where(LLMUsageLog.tenant_id == x_tenant_id).where(LLMUsageLog.created_at >= start))
    return APIEnvelope.ok({
        "total_commands": cmd_count.scalar() or 0,
        "total_leads": lead_count.scalar() or 0,
        "hot_leads": hot_count.scalar() or 0,
        "monthly_llm_cost": round(cost.scalar() or 0, 4),
    })
