import pytest
import random
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def test_submit_command_success(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Test",
        "email": f"cmd{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    d = reg.json()["data"]
    token = d.get("token", "")
    tenant_id = d.get("tenant_id", "")
    headers = {"Authorization": f"Bearer {token}", "x-tenant-id": tenant_id}
    response = await client.post("/api/v1/commands",
        json={"raw_input": "Generate 10 leads for SaaS in UK"},
        headers=headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "command_id" in data
    assert data["total_tasks"] > 0

async def test_submit_command_no_auth(client: AsyncClient):
    response = await client.post("/api/v1/commands", json={"raw_input": "test"})
    assert response.status_code in [401, 403, 422]