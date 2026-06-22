from fastapi import APIRouter, Request, HTTPException, Query
from services.social.whatsapp_handler import handle_whatsapp_message
from services.social.instagram_handler import handle_instagram_dm, handle_instagram_comment
from services.social.facebook_handler import handle_facebook_message, handle_facebook_lead_form
from services.social.whatsapp_client import WhatsAppClient
from configs.env.settings import settings
from observability.logging.logger import get_logger
import asyncio

logger = get_logger(__name__)
router = APIRouter()


@router.get('/webhook/meta')
async def verify_webhook(
    hub_mode:         str = Query(alias='hub.mode'),
    hub_verify_token: str = Query(alias='hub.verify_token'),
    hub_challenge:    str = Query(alias='hub.challenge'),
):
    """
    Meta webhook verification handshake.
    Must return hub.challenge as integer when tokens match.
    """
    if hub_mode == 'subscribe' and hub_verify_token == settings.META_WEBHOOK_VERIFY_TOKEN:
        logger.info('Meta webhook verified successfully')
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail='Verification failed')


@router.post('/webhook/meta')
async def receive_meta_event(request: Request):
    """
    CRITICAL: Must return 200 within 200ms or Meta disables the webhook.
    Always use asyncio.create_task() — never block this response.
    Must return EXACTLY the string 'EVENT_RECEIVED'.
    """
    signature  = request.headers.get('x-hub-signature-256', '')
    body_bytes = await request.body()

    if not WhatsAppClient.verify_signature(body_bytes, signature):
        logger.warning('Invalid Meta webhook signature — request rejected')
        raise HTTPException(status_code=401, detail='Invalid signature')

    body      = await request.json()
    tenant_id = await get_tenant_from_webhook(body)

    asyncio.create_task(route_meta_event(body, tenant_id))

    return 'EVENT_RECEIVED'


async def route_meta_event(body: dict, tenant_id: str):
    object_type = body.get('object', '')

    for entry in body.get('entry', []):
        try:
            if object_type == 'whatsapp_business_account':
                await handle_whatsapp_message(entry, tenant_id)

            elif object_type == 'instagram':
                for msg in entry.get('messaging', []):
                    await handle_instagram_dm(msg, tenant_id)
                for change in entry.get('changes', []):
                    if change.get('field') == 'comments':
                        await handle_instagram_comment(change, tenant_id)

            elif object_type == 'page':
                for msg in entry.get('messaging', []):
                    if 'message' in msg:
                        await handle_facebook_message(msg, tenant_id)
                for change in entry.get('changes', []):
                    if change.get('field') == 'leadgen':
                        await handle_facebook_lead_form(
                            change['value']['leadgen_id'],
                            change['value']['page_id'],
                            tenant_id
                        )

        except Exception as e:
            logger.error(f'Meta routing error: {e}', exc_info=True)


async def get_tenant_from_webhook(body: dict) -> str:
    # TODO: DB lookup by phone_number_id or page_id for multi-tenant
    return 'default_tenant_id'
