"""
Worker Manager — auto-starts workers on application startup.
Uses sequential execution within a command to ensure correct data flow.
Research → Sales → CRM pipeline runs in order, passing data directly.
Broadcasts real-time updates via WebSocket.
"""
import asyncio
import json
from observability.logging.logger import get_logger
from infrastructure.workers.error_recovery import error_recovery
from core.entity_resolver.resolver import entity_resolver

logger = get_logger(__name__)

AGENT_MAP = {
    "research": "services.research.agent",
    "marketing": "services.marketing.agent",
    "sales": "services.sales.agent",
    "crm": "services.crm.agent",
    "finance": "services.finance.agent",
    "hr": "services.hr.agent",
    "analytics": "services.analytics.agent",
    "operations": "services.crm.agent",
}

class WorkerManager:
    def __init__(self):
        self.running = False
        self.tasks = []

    async def start(self):
        self.running = True
        logger.info("🔧 Worker Manager starting...")
        self.tasks = [
            asyncio.create_task(self._worker_loop("worker-1")),
            asyncio.create_task(self._worker_loop("worker-2")),
            asyncio.create_task(self._worker_loop("worker-3")),
        ]
        logger.info("✅ 3 workers started and listening to Redis queue")

    async def stop(self):
        self.running = False
        for task in self.tasks:
            task.cancel()
        logger.info("Workers stopped")

    async def _worker_loop(self, worker_id: str):
        import redis.asyncio as redis_client
        from configs.env.settings import settings
        r = await redis_client.from_url(settings.REDIS_URL)
        try:
            await r.xgroup_create(settings.REDIS_STREAM_NAME, "workers", id="0", mkstream=True)
        except Exception:
            pass
        await r.aclose()
        logger.info(f"Worker {worker_id} listening...")
        while self.running:
            try:
                await self._process_one(worker_id)
            except Exception as e:
                logger.error(f"Worker {worker_id} error: {e}")
            await asyncio.sleep(0.3)

    async def _process_one(self, worker_id: str):
        import redis.asyncio as redis_client
        from configs.env.settings import settings
        from data.database import AsyncSessionLocal
        r = await redis_client.from_url(settings.REDIS_URL)
        try:
            messages = await r.xreadgroup(
                groupname="workers", consumername=worker_id,
                streams={settings.REDIS_STREAM_NAME: ">"},
                count=1, block=500
            )
            if not messages:
                return
            for stream, msgs in messages:
                for msg_id, fields in msgs:
                    try:
                        data_key = b"data" if b"data" in fields else "data"
                        raw_data = fields.get(data_key, fields.get("data", "{}"))
                        if isinstance(raw_data, bytes):
                            raw_data = raw_data.decode("utf-8")
                        task_data = json.loads(raw_data)

                        task_id = task_data.get("task_id", "")
                        if task_id == "T1":
                            logger.info(f"[{worker_id}] Running full pipeline for command {task_data.get('command_id', '')[:8]}")
                            async with AsyncSessionLocal() as db:
                                await self._run_pipeline(task_data, db, worker_id)
                                await db.commit()
                        else:
                            logger.info(f"[{worker_id}] Skipping {task_id} — handled by pipeline")

                        await r.xack(settings.REDIS_STREAM_NAME, "workers", msg_id)
                    except Exception as e:
                        logger.error(f"[{worker_id}] Task failed: {e}")
                        await r.xack(settings.REDIS_STREAM_NAME, "workers", msg_id)
        finally:
            await r.aclose()

    async def _run_pipeline(self, task_data: dict, db, worker_id: str):
        from sqlalchemy import select
        from data.models.task import Task
        from infrastructure.websocket.manager import ws_manager

        command_id = task_data.get("command_id", "")
        tenant_id = task_data.get("tenant_id", "")

        await asyncio.sleep(2)

        result = await db.execute(
            select(Task).where(Task.command_id == command_id).order_by(Task.task_id)
        )
        all_tasks = result.scalars().all()

        if not all_tasks:
            logger.error(f"No tasks found for command {command_id}")
            return

        await ws_manager.broadcast(tenant_id, "pipeline_started", {
            "command_id": command_id,
            "total_tasks": len(all_tasks)
        })

        previous_output = {}
        total_leads_stored = 0
        active_campaign_id = None

        has_parallel = any(
            isinstance(t.parameters.get('depends_on'), list)
            for t in all_tasks
            if t.parameters
        )

        if has_parallel:
            logger.info(f"[{worker_id}] Using DAG executor for parallel tasks")
            from infrastructure.dag.executor import dag_executor
            task_dicts = [
                {
                    "task_id": t.task_id,
                    "department": t.department,
                    "action": t.action,
                    "entity": t.entity,
                    "parameters": t.parameters,
                    "workflow": t.workflow,
                    "command_id": command_id,
                    "tenant_id": tenant_id,
                }
                for t in all_tasks
            ]
            dag_result = await dag_executor.execute(task_dicts, AGENT_MAP, tenant_id, db)
            logger.info(f"DAG completed: {dag_result.get('completed', [])}")
            await ws_manager.broadcast(tenant_id, "pipeline_completed", {
                "command_id": command_id,
                "message": "DAG pipeline complete",
            })
            return

        for task in all_tasks:
            task_dict = {
                "task_id": task.task_id,
                "department": task.department,
                "action": task.action,
                "entity": task.entity,
                "parameters": task.parameters,
                "workflow": task.workflow,
                "command_id": command_id,
                "tenant_id": tenant_id,
                "dependency_outputs": {"T_prev": previous_output} if previous_output else {},
                "campaign_id": active_campaign_id,
            }

            await ws_manager.broadcast(tenant_id, "task_started", {
                "task_id": task.task_id,
                "department": task.department,
                "action": task.action,
            })

            if task.approval_required:
                logger.info(f"[{worker_id}] Task {task.task_id} requires approval — sending to staging buffer")
                from sqlalchemy import update
                await db.execute(update(Task).where(Task.id == task.id).values(status="pending_approval"))
                await db.flush()
                # ✅ Stage in Redis so Staging Buffer UI shows it
                try:
                    from services.staging_buffer.buffer import staging_buffer as sb
                    await sb.stage(
                        tenant_id=tenant_id,
                        command_id=command_id,
                        task=task_dict,
                        result={},
                        risk_score=task.risk_score,
                    )
                    logger.info(f"[{worker_id}] ✅ Task {task.task_id} staged in Redis for approval")
                except Exception as e:
                    logger.error(f"Failed to stage task in Redis: {e}")
                await ws_manager.broadcast(tenant_id, "task_pending_approval", {
                    "task_id": task.task_id,
                    "department": task.department,
                    "action": task.action,
                    "risk_score": task.risk_score,
                })
                continue

            resolve_result = await entity_resolver.resolve(task_dict, tenant_id, db)
            if resolve_result.get("clarification_needed"):
                logger.warning(f"EntityResolver: Clarification needed for task {task.task_id}")
                from sqlalchemy import update
                await db.execute(update(Task).where(Task.id == task.id).values(status="pending_approval"))
                await db.flush()
                continue
            task_dict = resolve_result["task"]

            logger.info(f"[{worker_id}] Processing: {task.task_id} → {task.department}/{task.action}")
            try:
                output = await self._execute_agent(task_dict, db, tenant_id)
            except Exception as agent_error:
                recovery = await error_recovery.handle_task_failure(task.id, str(agent_error), db)
                if recovery["action"] == "retry":
                    logger.info(f"[{worker_id}] Retrying task {task.task_id}")
                    output = await self._execute_agent(task_dict, db, tenant_id)
                else:
                    logger.error(f"[{worker_id}] Task {task.task_id} failed permanently")
                    await ws_manager.broadcast(tenant_id, "task_failed", {"task_id": task.task_id, "error": str(agent_error)})
                    continue

            if output.get("agent") == "marketing" and output.get("campaign_id"):
                active_campaign_id = output["campaign_id"]
                logger.info(f"[{worker_id}] 📢 Campaign ID captured: {active_campaign_id}")

            if output.get("agent") == "research" and output.get("companies"):
                previous_output = output
            elif output.get("agent") == "sales":
                if not output.get("scored_leads") and previous_output.get("companies"):
                    from services.sales.agent import SalesAgent
                    temp_agent = SalesAgent()
                    scored = await temp_agent._score_leads({"tenant_id": tenant_id}, {"T_prev": previous_output})
                    output["scored_leads"] = scored.get("scored_leads", [])
                    output["hot"] = scored.get("hot", 0)
                    output["warm"] = scored.get("warm", 0)
                    output["cold"] = scored.get("cold", 0)
                    logger.info(f"Worker: Injected {len(output.get('scored_leads',[]))} scored leads into sales output")
                previous_output = output
            else:
                previous_output = output

            if output.get("agent") in ["sales", "crm"]:
                leads_count = len(output.get("scored_leads", output.get("leads", [])))
                if leads_count > 0:
                    total_leads_stored = leads_count

            logger.info(f"[{worker_id}] ✅ Completed: {task.task_id}")

            from sqlalchemy import update
            await db.execute(
                update(Task).where(Task.id == task.id).values(status="completed", result=output)
            )
            await db.flush()

            await ws_manager.broadcast(tenant_id, "task_completed", {
                "task_id": task.task_id,
                "department": task.department,
                "status": "completed",
            })

        await ws_manager.broadcast(tenant_id, "pipeline_completed", {
            "command_id": command_id,
            "leads_stored": total_leads_stored,
            "message": f"Pipeline complete — {total_leads_stored} leads stored",
        })

        await ws_manager.broadcast(tenant_id, "refresh_dashboard", {
            "leads_count": total_leads_stored,
        })

    async def _execute_agent(self, task_data: dict, db, tenant_id: str) -> dict:
        import importlib
        department = task_data.get("department", "crm")
        agent_module = AGENT_MAP.get(department, AGENT_MAP["crm"])

        try:
            from core.circuit_breaker import circuit_breaker
            from infrastructure.websocket.manager import ws_manager
            budget_check = await circuit_breaker.check_and_gate(tenant_id, db, ws_manager)
            if not budget_check.get("allowed"):
                logger.warning(f"🚨 Circuit breaker blocked {department}: {budget_check.get('reason')}")
                return {"status": "blocked", "agent": department, "reason": budget_check.get("reason")}

            mod = importlib.import_module(agent_module)
            agent = mod.agent
            result = await asyncio.wait_for(agent.execute(task_data), timeout=300)

            if department == "sales" and result.get("scored_leads"):
                from services.data_cleaner.agent import agent as cleaner
                clean_result = await cleaner.clean_leads(result["scored_leads"], tenant_id)
                cleaned_leads, rejected = clean_result
                logger.info(f"DataCleaner: {len(cleaned_leads)} clean, {len(rejected)} rejected")
                result["scored_leads"] = cleaned_leads
                result["rejected_leads"] = len(rejected)

            if department == "crm" and result.get("leads"):
                campaign_id = task_data.get("campaign_id")
                await self._store_leads(result["leads"], tenant_id, db, campaign_id)

            if department == "crm" and result.get("leads"):
                try:
                    from services.learning.feedback_loop import learning_engine
                    recommendations = await learning_engine.get_strategy_recommendations(tenant_id, db)
                    if recommendations.get("recommendations"):
                        logger.info(f"Learning insights: {recommendations.get('summary', '')}")
                except Exception as e:
                    logger.debug(f"Learning loop skipped: {e}")

            return result
        except Exception as e:
            logger.error(f"Agent {department} failed: {e}")
            return {"status": "failed", "agent": department, "error": str(e)}

    async def _store_leads(self, leads: list, tenant_id: str, db, campaign_id: str = None):
        from data.models.lead import Lead
        import uuid
        stored = 0
        for lead_data in leads:
            if not lead_data.get("company_name"):
                continue
            lead = Lead(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                company_name=lead_data.get("company_name", "Unknown"),
                domain=lead_data.get("domain"),
                industry=lead_data.get("industry"),
                location=lead_data.get("location"),
                contacts=lead_data.get("contacts", []),
                score=lead_data.get("score", 0),
                score_label=lead_data.get("score_label", "COLD"),
                stage="new",
                source=lead_data.get("source", "ai_generated"),
                campaign_id=campaign_id,
            )
            db.add(lead)
            stored += 1
        if stored > 0:
            await db.flush()
            logger.info(f"Stored {stored} leads to PostgreSQL")
            if campaign_id:
                try:
                    from sqlalchemy import update
                    from data.models.campaign import Campaign
                    await db.execute(
                        update(Campaign)
                        .where(Campaign.id == campaign_id)
                        .values(leads_generated=stored)
                    )
                    await db.flush()
                    logger.info(f"✅ Updated campaign {campaign_id} leads_generated={stored}")
                except Exception as e:
                    logger.error(f"Failed to update campaign leads count: {e}")

worker_manager = WorkerManager()