"""
Cost Tracking — every LLM call logged. Budget enforcement mandatory.
NEVER execute an LLM call without budget check.
"""
from core.model_registry.registry import get_model_cost
from observability.logging.logger import get_logger
logger = get_logger(__name__)

class CostTracker:
    async def check_budget(self, tenant_id: str, db) -> dict:
        from sqlalchemy import select, func
        from data.models.llm_usage_log import LLMUsageLog
        from datetime import datetime, date

        start_of_month = datetime(datetime.now().year, datetime.now().month, 1)
        result = await db.execute(
            select(func.sum(LLMUsageLog.total_cost_usd))
            .where(LLMUsageLog.tenant_id == tenant_id)
            .where(LLMUsageLog.created_at >= start_of_month)
        )
        current_spend = result.scalar() or 0.0

        from aibos_platform.tenant.service import tenant_service
        config = await tenant_service.get_config(tenant_id, db)
        budget = config.get("cost_budget_usd", 50.0)
        warn_pct = config.get("cost_warn_pct", 80)
        pct_used = (current_spend / budget * 100) if budget > 0 else 0

        if pct_used >= 100 and config.get("cost_block_on_exhaust", True):
            logger.error(f"BUDGET EXHAUSTED: tenant={tenant_id} spend=${current_spend:.2f} budget=${budget:.2f}")
            return {"allowed": False, "reason": "BUDGET_EXHAUSTED", "current_spend": current_spend, "budget": budget, "pct_used": pct_used}

        if pct_used >= 95:
            logger.warning(f"Budget 95% warning: tenant={tenant_id}")
        elif pct_used >= warn_pct:
            logger.warning(f"Budget {warn_pct}% warning: tenant={tenant_id}")

        return {"allowed": True, "current_spend": current_spend, "budget": budget, "pct_used": pct_used}

    async def log_usage(self, tenant_id: str, task_id: str, model_version: str, model_tier: str,
                        input_tokens: int, output_tokens: int, latency_ms: int, db):
        from data.models.llm_usage_log import LLMUsageLog
        cost = get_model_cost(model_version, input_tokens, output_tokens)
        log = LLMUsageLog(
            tenant_id=tenant_id, task_id=task_id,
            model_name=model_version.split("-")[0],
            model_version=model_version, model_tier=model_tier,
            input_tokens=input_tokens, output_tokens=output_tokens,
            total_cost_usd=cost, latency_ms=latency_ms,
        )
        db.add(log)
        await db.flush()
        logger.info(f"LLM usage logged: model={model_version} cost=${cost:.6f} tenant={tenant_id}")
        return cost

cost_tracker = CostTracker()
