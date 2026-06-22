from pydantic import BaseModel, Field
from typing import Optional, Literal, List
from datetime import datetime
from enum import Enum

class CommandStatus(str, Enum):
    RECEIVED = "received"
    PROCESSING = "processing"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"

class CommandPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class UCLTask(BaseModel):
    task_id: str
    department: str
    action: str
    entity: str
    parameters: dict = {}
    workflow: str
    approval_required: bool = False

class UCLPayload(BaseModel):
    command_id: str
    tenant_id: str
    intent: str
    tasks: List[UCLTask]
    schema_valid: bool = True
    pydantic_version: str = "v2"

class CommandCreate(BaseModel):
    raw_input: str = Field(..., min_length=1, max_length=5000)
    tenant_id: str
    user_id: str
    priority: CommandPriority = CommandPriority.MEDIUM

class CommandOut(BaseModel):
    id: str
    tenant_id: str
    user_id: str
    raw_input: str
    ucl_payload: Optional[dict] = None
    status: CommandStatus
    priority: CommandPriority
    execution_time_ms: Optional[int] = None
    created_at: datetime
    model_config = {"from_attributes": True}
