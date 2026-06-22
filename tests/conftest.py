import pytest
import pytest_asyncio
import random
from httpx import AsyncClient, ASGITransport
from faker import Faker
fake = Faker()

@pytest_asyncio.fixture(scope="function")
async def client():
    from main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", timeout=30.0) as c:
        yield c

@pytest.fixture
def tenant_headers():
    return {"x-tenant-id": "test-tenant-uuid-1234", "Authorization": "Bearer test-jwt-token"}
