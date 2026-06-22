import random
import logging
import asyncio
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from data.database import get_db
from shared.schemas.base import APIEnvelope
from core.ceo.controller import ceo_controller
from data.repositories.command_repo import command_repo
from data.repositories.task_repo import task_repo
from data.repositories.audit_repo import audit_repo
from infrastructure.task_queue.queue import task_queue
from configs.env.settings import settings
import redis.asyncio as aioredis
from services.communication.email_agent import agent as email_agent

logger = logging.getLogger(__name__)
router = APIRouter()

class CommandRequest(BaseModel):
    raw_input: str
    user_id: str = "user_001"
    priority: str = "medium"

@router.post("")
async def submit_command(
    data: CommandRequest,
    x_tenant_id: str = Header(...),
    db: AsyncSession = Depends(get_db)
):
    # 1. Store command tracking ledger entry
    cmd = await command_repo.create(db, tenant_id=x_tenant_id, user_id=data.user_id, raw_input=data.raw_input, priority=data.priority)

    # 2. Check tenant subscription plan limits
    from core.plan_enforcer import plan_enforcer
    from data.models.tenant import Tenant
    from sqlalchemy import select
    
    tenant = await db.execute(select(Tenant).where(Tenant.id == x_tenant_id))
    tenant_obj = tenant.scalar_one_or_none()
    tenant_plan = tenant_obj.plan if tenant_obj else "free"

    limit_check = await plan_enforcer.check_command_limit(x_tenant_id, tenant_plan, db)
    if not limit_check["allowed"]:
        await command_repo.update_status(db, cmd.id, "failed")
        return APIEnvelope.fail("PLAN_LIMIT_EXCEEDED", limit_check["reason"])

    # 3. CEO Controller Cognitive Handshake
    try:
        plan = await ceo_controller.process(command=data.raw_input, context={"tenant_plan": tenant_plan}, tenant_id=x_tenant_id, db=db)
    except ValueError as e:
        await command_repo.update_status(db, cmd.id, "failed")
        return APIEnvelope.fail("BUDGET_EXHAUSTED", str(e))

    # 4. Store UCL metadata state + decompose bulk tasks
    ucl = {"command_id": cmd.id, "tenant_id": x_tenant_id, "intent": plan["intent"], "tasks": plan["tasks"], "schema_valid": True}
    await command_repo.update_status(db, cmd.id, "processing", ucl_payload=ucl)
    await task_repo.create_bulk(db, command_id=cmd.id, tenant_id=x_tenant_id, tasks=plan["tasks"])

    # 5. Commit immutable audit log entry
    await audit_repo.log(db, x_tenant_id, "ai_agent", "ceo_controller", "command_processed", "commands", cmd.id, after={"intent": plan["intent"], "tasks": len(plan["tasks"])})

    # 6. Queue ONLY T1 tasks — Background workers handle cascading dependencies internally
    queued = 0
    pending = 0
    
    for task in plan["tasks"]:
        task_with_meta = {
            **task,
            "command_id": cmd.id,
            "tenant_id": x_tenant_id,
            "plan_type": "free",
        }
        
        if task.get("approval_required"):
            pending += 1
            
            # Stage immediately in high-speed Redis layer so the Staging Buffer UI can pull it
            try:
                from services.staging_buffer.buffer import staging_buffer as sb
                await sb.stage(
                    command_id=cmd.id,
                    tenant_id=x_tenant_id,
                    task=task_with_meta,
                    result={},
                    risk_score=task.get("risk_score", 70),
                )
            except Exception as e:
                logger.error(f"Failed to stage task {task.get('task_id')} in buffer: {e}")

            # Generate OTP challenge, write asynchronously to Redis, and send email concurrently
            try:
                otp = random.randint(100000, 999999)

                # Secure OTP storage in Redis with 10-minute TTL expiration via Asyncio Driver
                otp_key = f"aibos:otp:{cmd.id}:{task.get('task_id', 'T1')}"
                async_r = await aioredis.from_url(settings.REDIS_URL)
                await async_r.setex(otp_key, 600, str(otp))
                await async_r.aclose()

                # Dispatch non-blocking background notification task to separate thread worker
                asyncio.create_task(
                    email_agent.send_security_alert_otp(
                        to_email=settings.SMTP_USER,
                        command_input=data.raw_input,
                        task=task,
                        otp=otp
                    )
                )
                logger.info(f"✅ OTP {otp} staged asynchronously in Redis cache. Background worker email task generated.")
            except Exception as e:
                logger.error(f"Failed to process async verification infrastructure gate: {e}")

        elif task.get("task_id") == "T1":
            await task_queue.push(task_with_meta)
            queued += 1

    return APIEnvelope.ok({
        "command_id": cmd.id,
        "intent": plan["intent"],
        "total_tasks": len(plan["tasks"]),
        "queued": queued,
        "pending_approval": pending,
        "status": "processing",
        "message": f"Command dispatched — {queued} tasks running, {pending} need approval",
        "ucl": ucl,
    })

@router.get("/{command_id}")
async def get_command(command_id: str, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    cmd = await command_repo.get(db, command_id, x_tenant_id)
    if not cmd:
        raise HTTPException(404, "Command not found")
    return APIEnvelope.ok({"id": cmd.id, "status": cmd.status, "raw_input": cmd.raw_input, "ucl_payload": cmd.ucl_payload, "created_at": str(cmd.created_at)})

@router.get("")
async def list_commands(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    commands = await command_repo.list_by_tenant(db, x_tenant_id)
    return APIEnvelope.ok({"commands": [{"id": c.id, "status": c.status, "raw_input": c.raw_input[:100], "created_at": str(c.created_at)} for c in commands], "total": len(commands)})