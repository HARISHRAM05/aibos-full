from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class LeadScore(str, Enum):
    HOT = "HOT"
    WARM = "WARM"
    COLD = "COLD"

class ContactSchema(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    linkedin: Optional[str] = None

class LeadCreate(BaseModel):
    company_name: str = Field(..., min_length=1)
    domain: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    contacts: List[ContactSchema] = []
    source: Optional[str] = None
    campaign_id: Optional[str] = None
    tenant_id: str

class LeadUpdate(BaseModel):
    score: Optional[int] = None
    score_label: Optional[LeadScore] = None
    stage: Optional[str] = None
    deal_value: Optional[float] = None
    notes: Optional[str] = None

class LeadOut(BaseModel):
    id: str
    company_name: str
    domain: Optional[str]
    industry: Optional[str]
    location: Optional[str]
    contacts: list
    score: int
    score_label: LeadScore
    stage: str
    deal_value: Optional[float]
    tenant_id: str
    created_at: datetime
    model_config = {"from_attributes": True}
