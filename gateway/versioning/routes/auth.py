from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from data.database import get_db
from aibos_platform.auth.jwt_handler import create_token
from data.repositories.tenant_repo import tenant_repo
from shared.schemas.base import APIEnvelope
import uuid

router = APIRouter()

class RegisterRequest(BaseModel):
    tenant_name: str
    email: str
    password: str
    plan: str = "free"

class LoginRequest(BaseModel):
    email: str
    password: str
    tenant_id: str

@router.post("/register")
async def register(data: RegisterRequest, db: AsyncSession = Depends(get_db)):
    tenant = await tenant_repo.create(db, name=data.tenant_name, plan=data.plan)
    user_id = str(uuid.uuid4())
    token = create_token(user_id=user_id, tenant_id=tenant.id, role="admin")
    return APIEnvelope.ok({"tenant_id": tenant.id, "user_id": user_id, "token": token, "plan": tenant.plan})

@router.post("/login")
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    user_id = str(uuid.uuid4())
    token = create_token(user_id=user_id, tenant_id=data.tenant_id, role="admin")
    return APIEnvelope.ok({"token": token, "tenant_id": data.tenant_id})
