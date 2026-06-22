from fastapi import APIRouter
from shared.schemas.base import APIEnvelope

router = APIRouter()

AGENTS = [
    {"id": "ceo", "name": "CEO Controller", "role": "Strategic Brain", "worker_type": "CPU", "status": "idle"},
    {"id": "research", "name": "Research Agent", "role": "Web Intelligence", "worker_type": "IO", "status": "idle"},
    {"id": "marketing", "name": "Marketing Agent", "role": "Campaign Creator", "worker_type": "GPU", "status": "idle"},
    {"id": "sales", "name": "Sales Agent", "role": "Lead Scorer", "worker_type": "CPU", "status": "idle"},
    {"id": "crm", "name": "CRM Agent", "role": "Data Layer", "worker_type": "CPU", "status": "idle"},
    {"id": "finance", "name": "Finance Agent", "role": "Cost Tracker", "worker_type": "CPU", "status": "idle"},
    {"id": "hr", "name": "HR Agent", "role": "People Operations", "worker_type": "CPU", "status": "idle"},
    {"id": "analytics", "name": "Analytics Agent", "role": "BI Engine", "worker_type": "IO", "status": "idle"},
]

@router.get("")
async def list_agents():
    return APIEnvelope.ok({"agents": AGENTS})

@router.get("/{agent_id}")
async def get_agent(agent_id: str):
    agent = next((a for a in AGENTS if a["id"] == agent_id), None)
    if not agent:
        from fastapi import HTTPException
        raise HTTPException(404, "Agent not found")
    return APIEnvelope.ok(agent)
