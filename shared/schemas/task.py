from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    STAGING = "staging"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"

class WorkerType(str, Enum):
    CPU = "cpu"
    IO = "io"
    GPU = "gpu"

class TaskCreate(BaseModel):
    command_id: str
    tenant_id: str
    task_id: str
    department: str
    action: str
    entity: str
    parameters: dict = {}
    workflow: str
    approval_required: bool = False
    assigned_agent: Optional[str] = None
    worker_type: WorkerType = WorkerType.CPU

class TaskUpdate(BaseModel):
    status: Optional[TaskStatus] = None
    result: Optional[dict] = None
    error: Optional[str] = None
    risk_score: Optional[int] = None
    approval_required: Optional[bool] = None

class TaskOut(BaseModel):
    id: str
    command_id: str
    tenant_id: str
    task_id: str
    department: str
    action: str
    entity: str
    parameters: dict
    workflow: str
    status: TaskStatus
    risk_score: int = 0
    approval_required: bool
    assigned_agent: Optional[str]
    worker_type: WorkerType
    result: Optional[dict] = None
    error: Optional[str] = None
    retry_count: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None
    model_config = {"from_attributes": True}
