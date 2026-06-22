"""MFA API routes."""
from fastapi import APIRouter, Header
from pydantic import BaseModel
from typing import Optional
from shared.schemas.base import APIEnvelope
from security.mfa.totp_manager import totp_manager

router = APIRouter()

class VerifyOTPRequest(BaseModel):
    task_id: str
    otp_code: str

@router.get("/generate/{task_id}")
async def generate_otp(
    task_id: str,
    action: str = "sensitive_action",
    admin_email: Optional[str] = None,
    x_tenant_id: str = Header(...)
):
    """Generate and send OTP for a high-risk task via email."""
    result = await totp_manager.generate_and_send_otp(task_id, action, admin_email)
    return APIEnvelope.ok(result)

@router.post("/verify")
async def verify_otp(data: VerifyOTPRequest, x_tenant_id: str = Header(...)):
    """Verify OTP and unlock task execution."""
    result = totp_manager.verify_otp(data.task_id, data.otp_code)
    return APIEnvelope.ok(result)

@router.get("/status/{task_id}")
async def mfa_status(task_id: str, x_tenant_id: str = Header(...)):
    """Check if task has pending MFA."""
    pending = totp_manager.get_pending(task_id)
    return APIEnvelope.ok({
        "task_id": task_id,
        "mfa_pending": bool(pending),
        "expires_at": pending.get("expires_at"),
    })
