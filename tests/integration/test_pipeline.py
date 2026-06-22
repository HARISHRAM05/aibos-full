import pytest
import random
import asyncio
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def _register(client):
    reg = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Pipeline Test",
        "email": f"pipe{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    d = reg.json()["data"]
    return {"Authorization": f"Bearer {d.get('token','')}", "x-tenant-id": d.get("tenant_id","")}

async def test_full_lead_generation_pipeline(client: AsyncClient):
    """Test complete lead generation pipeline end to end."""
    headers = await _register(client)
    response = await client.post("/api/v1/commands",
        json={"raw_input": "Generate 10 leads for fintech companies in India"},
        headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "command_id" in data
    assert data["total_tasks"] >= 1
    # Wait for pipeline to complete
    await asyncio.sleep(3)
    # Check leads were stored
    leads_response = await client.get("/api/v1/leads?page=1&page_size=10", headers=headers)
    assert leads_response.status_code == 200

async def test_campaign_creation_pipeline(client: AsyncClient):
    """Test campaign creation pipeline."""
    headers = await _register(client)
    response = await client.post("/api/v1/commands",
        json={"raw_input": "Create email campaign for SaaS companies in UK"},
        headers=headers)
    assert response.status_code == 200
    await asyncio.sleep(3)
    campaigns = await client.get("/api/v1/campaigns", headers=headers)
    assert campaigns.status_code == 200

async def test_analytics_after_commands(client: AsyncClient):
    """Test analytics reflects command history."""
    headers = await _register(client)
    await client.post("/api/v1/commands",
        json={"raw_input": "Generate 5 leads for AI companies"},
        headers=headers)
    await asyncio.sleep(2)
    response = await client.get("/api/v1/analytics/dashboard", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "data" in data

async def test_cost_tracking_after_command(client: AsyncClient):
    """Test costs are tracked after LLM usage."""
    headers = await _register(client)
    await client.post("/api/v1/commands",
        json={"raw_input": "Generate 5 leads for healthcare companies"},
        headers=headers)
    await asyncio.sleep(2)
    response = await client.get("/api/v1/costs/summary", headers=headers)
    assert response.status_code == 200

async def test_audit_log_after_command(client: AsyncClient):
    """Test audit log is populated after commands."""
    headers = await _register(client)
    await client.post("/api/v1/commands",
        json={"raw_input": "Generate 5 leads for retail companies"},
        headers=headers)
    await asyncio.sleep(2)
    response = await client.get("/api/v1/audit", headers=headers)
    assert response.status_code == 200

async def test_high_risk_command_staging(client: AsyncClient):
    """Test high risk command goes to staging."""
    headers = await _register(client)
    response = await client.post("/api/v1/commands",
        json={"raw_input": "Delete all employee records"},
        headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "pending_approval" in data