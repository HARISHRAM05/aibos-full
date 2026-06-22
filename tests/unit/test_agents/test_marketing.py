import pytest
from services.marketing.agent import MarketingAgent

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def test_marketing_agent_creates_campaign():
    agent = MarketingAgent()
    task = {
        "task_id": "T1", "department": "marketing", "action": "create",
        "entity": "campaign",
        "parameters": {"target_audience": "fintech companies", "location": "India"},
        "tenant_id": "test-tenant"
    }
    result = await agent.execute(task)
    assert result["status"] == "completed"
    assert "campaign" in result