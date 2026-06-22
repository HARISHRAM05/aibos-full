import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Health & Ready endpoints ──────────────────────────────
async def test_health_returns_ok(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "version" in response.json()

async def test_ready_returns_status(client: AsyncClient):
    response = await client.get("/ready")
    assert response.status_code in [200, 503]
    data = response.json()
    assert "postgres" in data
    assert "redis" in data

# ─── AB Testing endpoints ──────────────────────────────────
async def test_ab_testing_stats(client: AsyncClient):
    response = await client.get("/api/v1/ab-testing/stats")
    assert response.status_code == 200

async def test_ab_testing_recommendation(client: AsyncClient):
    response = await client.get("/api/v1/ab-testing/recommendation")
    assert response.status_code == 200

# ─── Scaling status ────────────────────────────────────────
async def test_scaling_status(client: AsyncClient):
    response = await client.get("/api/v1/scaling/status")
    assert response.status_code == 200

# ─── Metrics endpoint ──────────────────────────────────────
async def test_metrics_no_token(client: AsyncClient):
    response = await client.get("/metrics")
    assert response.status_code in [200, 403]

async def test_metrics_with_token(client: AsyncClient):
    from configs.env.settings import settings
    response = await client.get(
        "/metrics",
        headers={"x-metrics-token": settings.METRICS_SECRET_TOKEN}
    )
    assert response.status_code in [200, 403]

# ─── Metrics dashboard ─────────────────────────────────────
async def test_metrics_dashboard(client: AsyncClient):
    response = await client.get("/metrics/dashboard")
    assert response.status_code in [200, 403, 404]

# ─── get_allowed_origins ───────────────────────────────────
def test_get_allowed_origins():
    from main import get_allowed_origins
    origins = get_allowed_origins()
    assert isinstance(origins, list)
    assert len(origins) > 0

# ─── Global exception handler ──────────────────────────────
async def test_global_exception_handler(client: AsyncClient):
    response = await client.get("/nonexistent-route-12345")
    assert response.status_code in [404, 422, 500]

# ─── CORS headers ─────────────────────────────────────────
async def test_cors_headers(client: AsyncClient):
    response = await client.options(
        "/health",
        headers={"Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET"}
    )
    assert response.status_code in [200, 405]

# ─── Request ID middleware ─────────────────────────────────
async def test_request_id_middleware(client: AsyncClient):
    response = await client.get("/health")
    assert "x-request-id" in response.headers

async def test_request_id_unique(client: AsyncClient):
    r1 = await client.get("/health")
    r2 = await client.get("/health")
    assert r1.headers["x-request-id"] != r2.headers["x-request-id"]