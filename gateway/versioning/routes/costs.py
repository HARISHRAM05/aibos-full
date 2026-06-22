from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from data.database import get_db
from shared.schemas.base import APIEnvelope
from data.models.llm_usage_log import LLMUsageLog
from observability.cost_monitoring.tracker import cost_tracker
from datetime import datetime

router = APIRouter()

@router.get("/summary")
async def get_cost_summary(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    budget_status = await cost_tracker.check_budget(x_tenant_id, db)
    start = datetime(datetime.now().year, datetime.now().month, 1)
    by_model = await db.execute(select(LLMUsageLog.model_name, LLMUsageLog.model_tier, func.sum(LLMUsageLog.total_cost_usd), func.count(LLMUsageLog.id)).where(LLMUsageLog.tenant_id == x_tenant_id).where(LLMUsageLog.created_at >= start).group_by(LLMUsageLog.model_name, LLMUsageLog.model_tier))
    models = [{"model": r[0], "tier": r[1], "cost": round(r[2], 6), "calls": r[3]} for r in by_model]
    return APIEnvelope.ok({**budget_status, "by_model": models})
