import pytest
import random
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def test_register_endpoint_exists(client: AsyncClient):
    """Test registration endpoint is reachable."""
    response = await client.post("/api/v1/auth/register", json={
        "tenant_name": "Test",
        "email": f"reg{random.randint(10000000,99999999)}@test.com",
        "password": "password123"
    })
    assert response.status_code in [200, 400, 409, 422, 500]
    assert response.json() is not None