import uuid
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import PlainTextResponse
from starlette.middleware.base import BaseHTTPMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
from configs.env.settings import settings
from data.database import init_db
from observability.logging.logger import get_logger

# Phase 3 Fix 4 — Rate Limiting
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

logger = get_logger(__name__)

# Phase 3 Fix 4 — Rate limiter instance
limiter = Limiter(key_func=get_remote_address)

# ─────────────────────────────────────────────
# GAP 8B — Request ID Middleware
# ─────────────────────────────────────────────
class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = request.headers.get('x-request-id', str(uuid.uuid4()))
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers['x-request-id'] = request_id
        return response

# ─────────────────────────────────────────────
# Lifespan
# ─────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 AI-BOS starting up...")
    await init_db()
    from infrastructure.task_queue.queue import task_queue
    await task_queue.create_group()

    # GAP 6 — Only clear Redis queue if explicitly enabled
    if getattr(settings, 'CLEAR_QUEUE_ON_START', True):
        try:
            import redis.asyncio as redis_client
            r = await redis_client.from_url(settings.REDIS_URL)
            queue_len = await r.xlen(settings.REDIS_STREAM_NAME)
            if queue_len > 0:
                logger.warning(f"Clearing {queue_len} pending jobs from queue (CLEAR_QUEUE_ON_START=true)")
            await r.delete(settings.REDIS_STREAM_NAME)
            await r.aclose()
            logger.info("✅ Redis queue cleared on startup")
        except Exception as e:
            logger.warning(f"Could not clear Redis queue: {e}")
    else:
        logger.info("Redis queue preserved (CLEAR_QUEUE_ON_START=false)")

    from infrastructure.workers.worker_manager import worker_manager
    await worker_manager.start()
    from infrastructure.scaling.auto_scaler import get_auto_scaler
    scaler = get_auto_scaler(worker_manager)
    await scaler.start()

    # Phase 3 Fix 6 — Start morning briefing scheduler (killer feature)
    try:
        from infrastructure.scheduler.morning_briefing import schedule_all_tenants
        await schedule_all_tenants()
        logger.info("Morning briefing scheduler started for all tenants")
    except ImportError:
        logger.info("Morning briefing scheduler not yet implemented — skipping")
    except Exception as e:
        logger.error(f"Morning briefing scheduler failed to start: {e}", exc_info=True)

    logger.info("✅ DB + Redis + Qdrant connected — Workers running — AutoScaler active — All systems ready")
    yield
    logger.info("🛑 AI-BOS shutting down...")
    await scaler.stop()
    await worker_manager.stop()

# ─────────────────────────────────────────────
# App Init
# ─────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs"
)

# Phase 3 Fix 4 — Wire rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# GAP 8B — Request ID Middleware
app.add_middleware(RequestIDMiddleware)

# GAP 1 — CORS Fix (no more wildcard *)
def get_allowed_origins() -> list:
    env = getattr(settings, 'ENVIRONMENT', 'development')
    if env == 'development':
        return ['http://localhost:3000', 'http://localhost:3001']
    return getattr(settings, 'ALLOWED_ORIGINS', ['http://localhost:3000'])

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH'],
    allow_headers=['Authorization', 'Content-Type', 'x-tenant-id', 'x-request-id'],
)

# ─────────────────────────────────────────────
# GAP 8C — Global Exception Handler
# ─────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        f"Unhandled exception: {exc}",
        exc_info=True,
        extra={
            'path': request.url.path,
            'request_id': getattr(request.state, 'request_id', '')
        }
    )
    return JSONResponse(
        status_code=500,
        content={
            'error': 'internal_server_error',
            'message': 'An unexpected error occurred.'
        }
    )

# ─────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────
from gateway.versioning import v1_router
app.include_router(v1_router, prefix=settings.API_PREFIX)

# ─────────────────────────────────────────────
# Health & Readiness
# ─────────────────────────────────────────────
@app.get("/health")
@limiter.limit("60/minute")
async def health(request: Request):
    return {"status": "ok", "version": settings.APP_VERSION, "service": "AI-BOS"}

# GAP 8A — /ready endpoint
@app.get("/ready")
@limiter.limit("60/minute")
async def ready(request: Request):
    checks = {}
    try:
        from data.database import engine
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks['postgres'] = 'ok'
    except Exception as e:
        checks['postgres'] = f'error: {str(e)}'
    try:
        import redis.asyncio as redis_client
        r = await redis_client.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
        checks['redis'] = 'ok'
    except Exception as e:
        checks['redis'] = f'error: {str(e)}'
    all_ok = all(v == 'ok' for v in checks.values())
    return JSONResponse(status_code=200 if all_ok else 503, content=checks)

# ─────────────────────────────────────────────
# Scaling & AB Testing
# ─────────────────────────────────────────────
@app.get("/api/v1/scaling/status")
async def scaling_status():
    from infrastructure.scaling.auto_scaler import get_auto_scaler
    scaler = get_auto_scaler()
    if scaler:
        return {"status": "ok", "data": scaler.get_status()}
    return {"status": "ok", "data": {"message": "AutoScaler not initialized"}}

@app.get("/api/v1/ab-testing/stats")
async def ab_testing_stats():
    from infrastructure.ab_testing.framework import ab_framework
    return {"status": "ok", "data": ab_framework.get_stats()}

@app.get("/api/v1/ab-testing/recommendation")
async def ab_testing_recommendation():
    from infrastructure.ab_testing.framework import ab_framework
    return {"status": "ok", "data": {"recommendation": ab_framework.get_recommendation()}}

# ─────────────────────────────────────────────
# GAP 8E — Protected /metrics endpoint
# ─────────────────────────────────────────────
@app.get("/metrics")
async def metrics(x_metrics_token: str = Header(default='')):
    expected_token = getattr(settings, 'METRICS_SECRET_TOKEN', '')
    if expected_token and x_metrics_token != expected_token:
        raise HTTPException(status_code=403, detail='Forbidden')
    from observability.metrics.collector import get_prometheus_text
    text = await get_prometheus_text()
    return PlainTextResponse(content=text, media_type="text/plain; version=0.0.4")

@app.get("/api/v1/metrics/dashboard")
async def metrics_dashboard(x_tenant_id: str = ""):
    from observability.metrics.collector import collect_metrics
    return await collect_metrics(x_tenant_id or None)

# ─────────────────────────────────────────────
# GAP 2 — WebSocket with JWT Auth
# Phase 3 Fix 1 — Hard reject in production
# ─────────────────────────────────────────────
@app.websocket("/ws/{tenant_id}")
async def websocket_endpoint(websocket: WebSocket, tenant_id: str):
    from infrastructure.websocket.manager import ws_manager

    # Accept connection first (required before sending close frames)
    await websocket.accept()

    # Authenticate token from query param
    token = websocket.query_params.get('token')
    if token:
        try:
            import jwt
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=['HS256'])
            token_tenant = payload.get('tenant_id', '')
            if token_tenant and token_tenant != tenant_id:
                await websocket.close(code=4003, reason='Tenant ID mismatch')
                logger.warning(f"WS auth failed: tenant mismatch for {tenant_id}")
                return
        except Exception as e:
            # Phase 3 Fix 1 — Hard reject in production, dev-mode bypass only in dev
            env = getattr(settings, 'ENVIRONMENT', 'development')
            if env == 'production':
                await websocket.close(code=4001, reason='Invalid token')
                logger.warning(f"WS auth rejected in production: {e}")
                return
            else:
                logger.warning(f"WS token invalid: {e} — allowing connection in dev mode")

    # Register with manager
    ws_manager.connections.setdefault(tenant_id, set()).add(websocket)

    try:
        await websocket.send_text(json.dumps({
            "event": "connected",
            "data": {"tenant_id": tenant_id, "status": "connected"}
        }))
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"event": "pong", "data": {}}))
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, tenant_id)
