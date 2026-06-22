from fastapi import APIRouter

# Existing routes — confirmed present in gateway/versioning/routes/
from gateway.versioning.routes.auth import router as auth_router
from gateway.versioning.routes.commands import router as commands_router
from gateway.versioning.routes.tasks import router as tasks_router
from gateway.versioning.routes.leads import router as leads_router
from gateway.versioning.routes.campaigns import router as campaigns_router
from gateway.versioning.routes.analytics import router as analytics_router
from gateway.versioning.routes.agents import router as agents_router
from gateway.versioning.routes.audit import router as audit_router
from gateway.versioning.routes.costs import router as costs_router
from gateway.versioning.routes.billing import router as billing_router
from gateway.versioning.routes.memory import router as memory_router
from gateway.versioning.routes.knowledge import router as knowledge_router
from gateway.versioning.routes.mfa import router as mfa_router
from gateway.versioning.routes.stripe_routes import router as stripe_router

# Phase 2 — Meta Webhook: one endpoint for WhatsApp + Instagram + Facebook
from gateway.versioning.routes.meta_webhook import router as meta_router

# NOTE: No prefix='/v1' here — main.py already adds /api/v1 via settings.API_PREFIX
v1_router = APIRouter()

# ── Core routes ───────────────────────────────────────────────────────────────
v1_router.include_router(auth_router,      prefix='/auth',      tags=['Auth'])
v1_router.include_router(commands_router,  prefix='/commands',  tags=['Commands'])
v1_router.include_router(tasks_router,     prefix='/tasks',     tags=['Tasks'])
v1_router.include_router(leads_router,     prefix='/leads',     tags=['Leads'])
v1_router.include_router(campaigns_router, prefix='/campaigns', tags=['Campaigns'])
v1_router.include_router(analytics_router, prefix='/analytics', tags=['Analytics'])
v1_router.include_router(agents_router,    prefix='/agents',    tags=['Agents'])
v1_router.include_router(audit_router,     prefix='/audit',     tags=['Audit'])
v1_router.include_router(costs_router,     prefix='/costs',     tags=['Costs'])
v1_router.include_router(billing_router,   prefix='/billing',   tags=['Billing'])
v1_router.include_router(memory_router,    prefix='/memory',    tags=['Memory'])
v1_router.include_router(knowledge_router, prefix='/knowledge', tags=['Knowledge'])
v1_router.include_router(mfa_router,       prefix='/mfa',       tags=['MFA'])
v1_router.include_router(stripe_router,    prefix='/stripe',    tags=['Stripe'])

# ── Phase 2: Meta Webhook ─────────────────────────────────────────────────────
v1_router.include_router(meta_router, tags=['Meta Webhooks'])