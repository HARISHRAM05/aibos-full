from fastapi import APIRouter
from gateway.versioning.routes import commands, tasks, leads, agents, analytics, costs, audit, memory, knowledge, auth, campaigns
from gateway.versioning.routes import billing as billing_routes
from gateway.versioning.routes import mfa as mfa_routes
from gateway.versioning.routes.webhooks import whatsapp as webhook_routes

v1_router = APIRouter()
v1_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
v1_router.include_router(commands.router, prefix="/commands", tags=["Commands"])
v1_router.include_router(tasks.router, prefix="/tasks", tags=["Tasks"])
v1_router.include_router(leads.router, prefix="/leads", tags=["Leads"])
v1_router.include_router(agents.router, prefix="/agents", tags=["Agents"])
v1_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
v1_router.include_router(costs.router, prefix="/costs", tags=["Costs"])
v1_router.include_router(audit.router, prefix="/audit", tags=["Audit"])
v1_router.include_router(memory.router, prefix="/memory", tags=["Memory"])
v1_router.include_router(knowledge.router, prefix="/knowledge", tags=["CEO Training"])
v1_router.include_router(campaigns.router, prefix="/campaigns", tags=["Campaigns"])
v1_router.include_router(billing_routes.router, prefix="/billing", tags=["billing"])
