import pytest
from httpx import AsyncClient
pytestmark = pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
async def test_ready_endpoint(client: AsyncClient):
    response = await client.get("/ready")
    assert response.status_code in [200, 503]
    assert "postgres" in response.json()
async def test_request_id_in_response(client: AsyncClient):
    response = await client.get("/health")
    assert "x-request-id" in response.headers
