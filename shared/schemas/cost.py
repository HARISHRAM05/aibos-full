from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime


class LLMUsageLogCreate(BaseModel):
    model_config = {'protected_namespaces': ()}

    tenant_id: str
    task_id: Optional[str] = None
    model_name: str
    model_version: str
    model_tier: Literal["cheap", "medium", "premium"]
    input_tokens: int
    output_tokens: int
    total_cost_usd: float
    latency_ms: int
    ab_test_group: Optional[str] = None


class LLMUsageLogOut(BaseModel):
    model_config = {'protected_namespaces': (), 'from_attributes': True}

    id: str
    tenant_id: str
    model_name: str
    model_version: str
    model_tier: str
    input_tokens: int
    output_tokens: int
    total_cost_usd: float
    latency_ms: int
    created_at: datetime