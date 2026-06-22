"""Billing API routes."""
from fastapi import APIRouter, Header, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from shared.schemas.base import APIEnvelope
from services.billing.plans import billing_manager
from data.database import get_db

router = APIRouter()

@router.get("/plans")
async def get_plans():
    return APIEnvelope.ok({"plans": billing_manager.get_all_plans()})

@router.get("/usage")
async def get_usage(x_tenant_id: str = Header(...)):
    return APIEnvelope.ok({
        "tenant_id": x_tenant_id,
        "plan": "free",
        "usage": {
            "commands_this_month": 0,
            "leads_this_month": 0,
            "llm_cost_usd": 0.0,
        }
    })

@router.get("/nemoclaw/status")
async def nemoclaw_status():
    return APIEnvelope.ok({
        "nemoclaw": {
            "version": "1.0",
            "status": "active",
            "layers": ["risk_scoring", "policy_engine", "compliance", "human_approval", "audit_intelligence"],
            "description": "Neural Execution Monitoring & Operational Control Law"
        }
    })

@router.post("/learning/record-conversion")
async def record_conversion(
    lead_id: str,
    converted: bool,
    deal_value: float = 0.0,
    x_tenant_id: str = Header(...),
    db: AsyncSession = Depends(get_db)
):
    """Record lead conversion for recursive learning."""
    from services.learning.feedback_loop import learning_engine
    await learning_engine.record_conversion(x_tenant_id, lead_id, converted, deal_value, db)
    await db.commit()
    return APIEnvelope.ok({"message": "Conversion recorded — AI learning updated"})

@router.get("/learning/recommendations")
async def get_recommendations(
    x_tenant_id: str = Header(...),
    db: AsyncSession = Depends(get_db)
):
    """Get AI strategy recommendations based on learned patterns."""
    from services.learning.feedback_loop import learning_engine
    recommendations = await learning_engine.get_strategy_recommendations(x_tenant_id, db)
    return APIEnvelope.ok(recommendations)