from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
from data.database import get_db
from shared.schemas.base import APIEnvelope
from services.staging_buffer.buffer import staging_buffer
from data.repositories.task_repo import task_repo
from data.repositories.audit_repo import audit_repo

router = APIRouter()

class ApprovalRequest(BaseModel):
    reason: Optional[str] = None
    otp: Optional[str] = None
    command_id: Optional[str] = None

class EditRequest(BaseModel):
    edited_result: dict
    reason: Optional[str] = None

@router.get("/pending")
async def get_pending_tasks(x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    pending = await task_repo.get_pending_approval(db, x_tenant_id)
    staged = await staging_buffer.get_pending(x_tenant_id)
    db_staged = [{"task_id": t.task_id, "id": t.id, "department": t.department, "action": t.action, "entity": t.entity, "parameters": t.parameters, "workflow": t.workflow, "risk_score": t.risk_score, "command_id": t.command_id, "status": t.status} for t in pending]
    return APIEnvelope.ok({"pending_db": len(pending), "staged": staged + db_staged})

def verify_otp(command_id: str, task_id: str, otp: str):
    from configs.env.settings import settings
    import redis as sync_redis
    if not otp or not otp.strip():
        raise HTTPException(status_code=400, detail="OTP_REQUIRED: Please enter the OTP from your email.")
    otp_key = f"aibos:otp:{command_id}:{task_id}"
    r = sync_redis.from_url(settings.REDIS_URL)
    stored_otp = r.get(otp_key)
    r.close()
    if stored_otp is None:
        raise HTTPException(status_code=400, detail="OTP_EXPIRED: OTP has expired or is invalid. Re-run the command to get a new OTP.")
    if stored_otp.decode().strip() != str(otp).strip():
        raise HTTPException(status_code=400, detail="OTP_INVALID: Invalid OTP. Check your email and try again.")
    # Verified — delete so it cannot be reused
    r = sync_redis.from_url(settings.REDIS_URL)
    r.delete(otp_key)
    r.close()

@router.post("/{task_id}/approve")
async def approve_task(task_id: str, data: ApprovalRequest, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    # Use command_id sent directly from frontend — no Redis lookup needed
    command_id = data.command_id
    if not command_id:
        # Fallback — search staged items
        staged_items = await staging_buffer.get_pending(x_tenant_id)
        command_id = next((i.get("command_id") for i in staged_items if i.get("task", {}).get("task_id") == task_id), None)
    if command_id:
        verify_otp(command_id, task_id, data.otp or "")
    await staging_buffer.approve(x_tenant_id, "cmd", task_id, db)
    await audit_repo.log(db, x_tenant_id, "human", "admin", "task_approved", "tasks", task_id, after={"approved": True})
    return APIEnvelope.ok({"approved": True, "task_id": task_id})

@router.post("/{task_id}/reject")
async def reject_task(task_id: str, data: ApprovalRequest, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    # Use command_id sent directly from frontend — no Redis lookup needed
    command_id = data.command_id
    if not command_id:
        # Fallback — search staged items
        staged_items = await staging_buffer.get_pending(x_tenant_id)
        command_id = next((i.get("command_id") for i in staged_items if i.get("task", {}).get("task_id") == task_id), None)
    if command_id:
        verify_otp(command_id, task_id, data.otp or "")
    reason = data.reason or "Rejected by admin"
    await staging_buffer.reject(x_tenant_id, "cmd", task_id, reason, db)
    await audit_repo.log(db, x_tenant_id, "human", "admin", "task_rejected", "tasks", task_id, after={"rejected": True, "reason": reason})
    return APIEnvelope.ok({"rejected": True, "task_id": task_id, "reason": reason})

@router.put("/{task_id}/edit")
async def edit_task(task_id: str, data: EditRequest, x_tenant_id: str = Header(...), db: AsyncSession = Depends(get_db)):
    await audit_repo.log(db, x_tenant_id, "human", "admin", "task_edited", "tasks", task_id, after={"edited": True, "result": data.edited_result})
    return APIEnvelope.ok({"edited": True, "task_id": task_id, "result": data.edited_result})