"""WhatsApp webhook routes — Meta Cloud API v23.0."""
from fastapi import APIRouter, Request, Header, Query
from shared.schemas.base import APIEnvelope
from services.omnichannel.whatsapp_manager import whatsapp_manager

router = APIRouter()

@router.get("/whatsapp")
async def whatsapp_verify(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Meta WhatsApp webhook verification."""
    from configs.env.settings import settings
    verify_token = getattr(settings, 'META_VERIFY_TOKEN', 'aibos_verify_token')
    if hub_mode == "subscribe" and hub_verify_token == verify_token:
        return int(hub_challenge)
    return {"error": "Verification failed"}

@router.post("/whatsapp")
async def whatsapp_webhook(request: Request, x_tenant_id: str = Header(...)):
    """Handle incoming WhatsApp messages from boss via Meta Cloud API."""
    data = await request.json()

    # Meta Cloud API webhook format
    try:
        entry = data.get("entry", [])
        for e in entry:
            changes = e.get("changes", [])
            for change in changes:
                value = change.get("value", {})
                messages = value.get("messages", [])
                for msg in messages:
                    msg_type = msg.get("type", "")
                    if msg_type == "text":
                        message_text = msg.get("text", {}).get("body", "")
                        from_number = msg.get("from", "")
                        if message_text and from_number:
                            from data.database import AsyncSessionLocal
                            async with AsyncSessionLocal() as db:
                                reply = await whatsapp_manager.handle_boss_command(
                                    message_text, x_tenant_id, db
                                )
                                await whatsapp_manager.send_message(reply, to=from_number)
    except Exception as e:
        from observability.logging.logger import get_logger
        get_logger(__name__).error(f"WhatsApp webhook error: {e}")

    return {"status": "received"}

@router.post("/meta")
async def meta_webhook(request: Request, x_tenant_id: str = Header(...)):
    """Handle incoming Meta (IG/FB) webhook events."""
    data = await request.json()
    from services.omnichannel.meta_manager import meta_manager
    from data.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        result = await meta_manager.handle_webhook_event(data, x_tenant_id, db)
        await db.commit()
    return APIEnvelope.ok(result)

@router.get("/meta")
async def meta_webhook_verify(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """Meta webhook verification endpoint."""
    from configs.env.settings import settings
    verify_token = getattr(settings, 'META_VERIFY_TOKEN', 'aibos_verify_token')
    if hub_mode == "subscribe" and hub_verify_token == verify_token:
        return int(hub_challenge)
    return {"error": "Verification failed"}