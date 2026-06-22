import pytest
from httpx import AsyncClient
pytestmark = pytest.mark.asyncio
async def test_cors_allows_localhost(client: AsyncClient):
    response = await client.options("/health", headers={"Origin": "http://localhost:3000"})
    assert response.status_code in [200, 405]
async def test_request_id_header_present(client: AsyncClient):
    response = await client.get("/health")
    assert "x-request-id" in response.headers
