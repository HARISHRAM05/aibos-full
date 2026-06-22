from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime

class AuditLogCreate(BaseModel):
    tenant_id: str
    actor_type: Literal["ai_agent", "human", "system"]
    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    before_state: Optional[dict] = None
    after_state: Optional[dict] = None
    ip_address: Optional[str] = None

class AuditLogOut(BaseModel):
    id: str
    tenant_id: str
    actor_type: str
    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    before_state: Optional[dict]
    after_state: Optional[dict]
    created_at: datetime
    model_config = {"from_attributes": True}
