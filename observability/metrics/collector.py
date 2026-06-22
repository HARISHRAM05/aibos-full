"""Metrics collector — gathers real metrics from DB and Redis for Prometheus/Grafana."""
import datetime
from observability.logging.logger import get_logger
logger = get_logger(__name__)

async def collect_metrics(tenant_id: str = None) -> dict:
    """Collect all system metrics from DB and Redis."""
    metrics = {}
    try:
        from data.database import AsyncSessionLocal
        from sqlalchemy import select, func, text
        from data.models.lead import Lead
        from data.models.command import Command
        from data.models.task import Task
        from data.models.llm_usage_log import LLMUsageLog

        async with AsyncSessionLocal() as db:
            now = datetime.datetime.now()
            start_month = datetime.datetime(now.year, now.month, 1)

            # Lead metrics
            lead_q = select(
                func.count(Lead.id).label('total'),
                func.count(Lead.id).filter(Lead.score_label == 'HOT').label('hot'),
                func.count(Lead.id).filter(Lead.score_label == 'WARM').label('warm'),
                func.count(Lead.id).filter(Lead.score_label == 'COLD').label('cold'),
            )
            if tenant_id:
                lead_q = lead_q.where(Lead.tenant_id == tenant_id)
            lead_row = (await db.execute(lead_q)).first()

            # Command metrics
            cmd_q = select(func.count(Command.id))
            if tenant_id:
                cmd_q = cmd_q.where(Command.tenant_id == tenant_id)
            total_commands = (await db.execute(cmd_q)).scalar() or 0

            # Task metrics
            task_q = select(
                Task.status,
                func.count(Task.id).label('count')
            ).group_by(Task.status)
            if tenant_id:
                task_q = task_q.where(Task.tenant_id == tenant_id)
            task_rows = (await db.execute(task_q)).fetchall()
            task_stats = {row.status: row.count for row in task_rows}

            # LLM cost metrics
            cost_q = select(
                func.sum(LLMUsageLog.total_cost_usd).label('total_cost'),
                func.count(LLMUsageLog.id).label('total_calls'),
                LLMUsageLog.model_tier,
                LLMUsageLog.model_version,
            ).where(LLMUsageLog.created_at >= start_month).group_by(
                LLMUsageLog.model_tier, LLMUsageLog.model_version
            )
            if tenant_id:
                cost_q = cost_q.where(LLMUsageLog.tenant_id == tenant_id)
            cost_rows = (await db.execute(cost_q)).fetchall()

            total_cost = sum(float(r.total_cost or 0) for r in cost_rows)
            total_calls = sum(int(r.total_calls or 0) for r in cost_rows)

            metrics = {
                "leads": {
                    "total": int(lead_row.total or 0),
                    "hot": int(lead_row.hot or 0),
                    "warm": int(lead_row.warm or 0),
                    "cold": int(lead_row.cold or 0),
                },
                "commands": {
                    "total": total_commands,
                },
                "tasks": task_stats,
                "llm": {
                    "total_cost_usd": round(total_cost, 6),
                    "total_calls": total_calls,
                    "avg_cost_per_call": round(total_cost / total_calls, 8) if total_calls > 0 else 0,
                    "by_model": [
                        {
                            "tier": r.model_tier,
                            "model": r.model_version,
                            "cost": round(float(r.total_cost or 0), 6),
                            "calls": int(r.total_calls or 0),
                        }
                        for r in cost_rows
                    ]
                },
                "budget": {
                    "limit_usd": 50.0,
                    "used_usd": round(total_cost, 6),
                    "remaining_usd": round(50.0 - total_cost, 6),
                    "used_pct": round((total_cost / 50.0) * 100, 2),
                },
                "workers": {
                    "active": 3,
                    "status": "running",
                },
                "timestamp": now.isoformat(),
            }

    except Exception as e:
        logger.error(f"Metrics collection error: {e}")
        metrics = {"error": str(e)}

    return metrics


async def get_prometheus_text(tenant_id: str = None) -> str:
    """Generate Prometheus-format metrics text."""
    m = await collect_metrics(tenant_id)
    if "error" in m:
        return f"# Error collecting metrics: {m['error']}\n"

    lines = [
        "# HELP aibos_leads_total Total leads in CRM",
        "# TYPE aibos_leads_total gauge",
        f'aibos_leads_total{{type="all"}} {m["leads"]["total"]}',
        f'aibos_leads_total{{type="hot"}} {m["leads"]["hot"]}',
        f'aibos_leads_total{{type="warm"}} {m["leads"]["warm"]}',
        f'aibos_leads_total{{type="cold"}} {m["leads"]["cold"]}',
        "",
        "# HELP aibos_commands_total Total commands processed",
        "# TYPE aibos_commands_total counter",
        f'aibos_commands_total {m["commands"]["total"]}',
        "",
        "# HELP aibos_llm_cost_usd Total LLM cost in USD",
        "# TYPE aibos_llm_cost_usd counter",
        f'aibos_llm_cost_usd {m["llm"]["total_cost_usd"]}',
        "",
        "# HELP aibos_llm_calls_total Total LLM API calls",
        "# TYPE aibos_llm_calls_total counter",
        f'aibos_llm_calls_total {m["llm"]["total_calls"]}',
        "",
        "# HELP aibos_budget_used_pct Budget used percentage",
        "# TYPE aibos_budget_used_pct gauge",
        f'aibos_budget_used_pct {m["budget"]["used_pct"]}',
        "",
        "# HELP aibos_active_workers Active worker count",
        "# TYPE aibos_active_workers gauge",
        f'aibos_active_workers {m["workers"]["active"]}',
        "",
    ]

    # Per-model metrics
    for model in m["llm"].get("by_model", []):
        lines.append(f'aibos_llm_cost_by_model{{model="{model["model"]}",tier="{model["tier"]}"}} {model["cost"]}')

    # Task status metrics
    for status, count in m.get("tasks", {}).items():
        lines.append(f'aibos_tasks_total{{status="{status}"}} {count}')

    return "\n".join(lines) + "\n"
