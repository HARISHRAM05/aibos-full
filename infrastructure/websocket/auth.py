# ============================================================
# NEW FILE — Create this file at:
# infrastructure/websocket/auth.py
# ============================================================
import jwt
from configs.env.settings import settings
from fastapi import WebSocket

async def authenticate_websocket(websocket: WebSocket, tenant_id: str) -> dict:
    """
    Validates JWT token passed as query param: /ws/{tenant_id}?token=eyJ...
    Returns decoded token payload or closes connection.
    """
    token = websocket.query_params.get('token')
    if not token:
        await websocket.close(code=4001, reason='Missing authentication token')
        raise ValueError('No token provided')
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
        if payload.get('tenant_id') != tenant_id:
            await websocket.close(code=4003, reason='Tenant ID mismatch')
            raise ValueError('Tenant ID mismatch')
        return payload
    except jwt.ExpiredSignatureError:
        await websocket.close(code=4001, reason='Token expired')
        raise ValueError('Token expired')
    except jwt.InvalidTokenError:
        await websocket.close(code=4001, reason='Invalid token')
        raise ValueError('Invalid token')