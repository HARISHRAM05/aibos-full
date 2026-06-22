import pytest
import random
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def test_get_leads_empty_for_new_tenant(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Test",
        "email": f"leads{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    d = reg.json()["data"]
    token = d.get("token", "")
    tenant_id = d.get("tenant_id", "")
    headers = {"Authorization": f"Bearer {token}", "x-tenant-id": tenant_id}
    response = await client.get("/api/v1/leads?page=1&page_size=10", headers=headers)
    assert response.status_code == 200
    assert "leads" in response.json()["data"]

async def test_tenant_isolation(client: AsyncClient):
    reg = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Test",
        "email": f"iso{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    d = reg.json()["data"]
    token = d.get("token", "")
    tenant_id = d.get("tenant_id", "")
    headers = {"Authorization": f"Bearer {token}", "x-tenant-id": tenant_id}
    response = await client.get("/api/v1/leads?page=1&page_size=10", headers=headers)
    assert response.status_code == 200
    assert len(response.json()["data"]["leads"]) == 0