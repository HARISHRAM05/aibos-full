"""Stripe payment routes."""
from fastapi import APIRouter, Header, Request
from shared.schemas.base import APIEnvelope
from services.billing.stripe_integration import stripe_manager

router = APIRouter()

@router.get("/status")
async def stripe_status():
    return APIEnvelope.ok({"stripe_available": stripe_manager.is_available()})

@router.post("/subscribe")
async def subscribe(plan: str, x_tenant_id: str = Header(...)):
    """Subscribe tenant to a plan."""
    result = await stripe_manager.create_subscription(x_tenant_id, plan)
    return APIEnvelope.ok(result)

@router.post("/cancel")
async def cancel(subscription_id: str, x_tenant_id: str = Header(...)):
    result = await stripe_manager.cancel_subscription(subscription_id)
    return APIEnvelope.ok(result)

@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    result = await stripe_manager.handle_webhook(payload, sig_header)
    return result

@router.get("/invoices")
async def get_invoices(x_tenant_id: str = Header(...)):
    invoices = await stripe_manager.get_invoices(x_tenant_id)
    return APIEnvelope.ok({"invoices": invoices})
