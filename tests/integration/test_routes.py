import pytest
import random
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def _register(client):
    reg = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Test",
        "email": f"routes{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    d = reg.json()["data"]
    return {"Authorization": f"Bearer {d.get('token','')}", "x-tenant-id": d.get("tenant_id","")}

async def test_agents_list(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/agents", headers=headers)
    assert response.status_code == 200

async def test_costs_summary(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/costs/summary", headers=headers)
    assert response.status_code == 200

async def test_audit_log(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/audit", headers=headers)
    assert response.status_code == 200

async def test_memory_list(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/memory", headers=headers)
    assert response.status_code == 200

async def test_staging_pending(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/tasks/pending", headers=headers)
    assert response.status_code == 200

async def test_leads_list(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/leads?page=1&page_size=10", headers=headers)
    assert response.status_code == 200

async def test_campaigns_list(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/campaigns", headers=headers)
    assert response.status_code == 200

async def test_analytics_dashboard(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/analytics/dashboard", headers=headers)
    assert response.status_code == 200

async def test_health(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200

async def test_ready(client: AsyncClient):
    response = await client.get("/ready")
    assert response.status_code in [200, 503]

async def test_ab_testing_stats(client: AsyncClient):
    response = await client.get("/api/v1/ab-testing/stats")
    assert response.status_code == 200

async def test_ab_testing_recommendation(client: AsyncClient):
    response = await client.get("/api/v1/ab-testing/recommendation")
    assert response.status_code == 200

async def test_scaling_status(client: AsyncClient):
    response = await client.get("/api/v1/scaling/status")
    assert response.status_code == 200

async def test_submit_command_generates_leads(client: AsyncClient):
    headers = await _register(client)
    response = await client.post("/api/v1/commands",
        json={"raw_input": "Generate 5 leads for SaaS in UK"},
        headers=headers)
    assert response.status_code == 200
    assert "command_id" in response.json()["data"]

async def test_create_campaign_via_command(client: AsyncClient):
    headers = await _register(client)
    response = await client.post("/api/v1/commands",
        json={"raw_input": "Create email campaign for fintech in India"},
        headers=headers)
    assert response.status_code == 200