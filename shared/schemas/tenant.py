from pydantic import BaseModel, EmailStr
from typing import Optional, Literal
from datetime import datetime
import uuid

class TenantConfig(BaseModel):
    cost_budget_usd: float = 50.0
    cost_warn_pct: int = 80
    cost_block_on_exhaust: bool = True
    cost_alert_email: Optional[str] = None
    feature_flags: dict = {}

class TenantCreate(BaseModel):
    name: str
    plan: Literal["free", "starter", "pro", "enterprise"] = "free"
    config: TenantConfig = TenantConfig()

class TenantOut(BaseModel):
    id: str
    name: str
    plan: str
    status: str
    config: dict
    created_at: datetime
    model_config = {"from_attributes": True}
