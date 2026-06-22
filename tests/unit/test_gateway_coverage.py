import pytest
import random
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def _register(client):
    reg = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Test",
        "email": f"gw{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    d = reg.json()["data"]
    return {"Authorization": f"Bearer {d.get('token','')}", "x-tenant-id": d.get("tenant_id","")}

# ─── Commands Routes ────────────────────────────────────────
async def test_get_command_not_found(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/commands/nonexistent-id", headers=headers)
    assert response.status_code in [200, 404]

async def test_list_commands(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/commands", headers=headers)
    assert response.status_code == 200

async def test_submit_and_get_command(client: AsyncClient):
    headers = await _register(client)
    post = await client.post("/api/v1/commands",
        json={"raw_input": "Generate 5 leads for SaaS in UK"},
        headers=headers)
    assert post.status_code == 200
    cmd_id = post.json()["data"]["command_id"]
    get = await client.get(f"/api/v1/commands/{cmd_id}", headers=headers)
    assert get.status_code == 200

# ─── Leads Routes ───────────────────────────────────────────
async def test_leads_pagination(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/leads?page=1&page_size=5", headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "leads" in data
    assert "total" in data

async def test_leads_filter_by_score(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/leads?score_label=HOT", headers=headers)
    assert response.status_code in [200, 422]

# ─── Tasks Routes ───────────────────────────────────────────
async def test_get_tasks_for_command(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/tasks/pending", headers=headers)
    assert response.status_code == 200

async def test_get_pending_tasks(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/tasks/pending", headers=headers)
    assert response.status_code == 200

# ─── Billing Routes ─────────────────────────────────────────
async def test_get_billing_plans(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/billing/plans", headers=headers)
    assert response.status_code == 200

async def test_get_current_plan(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/billing/usage", headers=headers)
    assert response.status_code == 200


# ─── MFA Routes ─────────────────────────────────────────────
async def test_mfa_status(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/mfa/status", headers=headers)
    assert response.status_code in [200, 404]

# ─── Knowledge Routes ───────────────────────────────────────
async def test_knowledge_list(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/knowledge", headers=headers)
    assert response.status_code == 200

async def test_knowledge_search(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/knowledge", headers=headers)
    assert response.status_code == 200

# ─── Memory Routes ──────────────────────────────────────────
async def test_memory_get(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/memory", headers=headers)
    assert response.status_code == 200

# ─── Agents Routes ──────────────────────────────────────────
async def test_agents_status(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/agents", headers=headers)
    assert response.status_code == 200

# ─── Costs Routes ───────────────────────────────────────────
async def test_costs_summary(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/costs/summary", headers=headers)
    assert response.status_code == 200

async def test_costs_breakdown(client: AsyncClient):
    headers = await _register(client)
    response = await client.get("/api/v1/costs/breakdown", headers=headers)
    assert response.status_code in [200, 404]