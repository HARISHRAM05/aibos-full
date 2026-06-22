import pytest
from services.sales.agent import SalesAgent

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def test_sales_agent_scores_leads():
    agent = SalesAgent()
    companies = [{"company_name": "Test Corp", "domain": "testcorp.com",
        "industry": "SaaS", "location": "UK",
        "contacts": [{"name": "John", "email": "john@test.com", "role": "CEO"}]}]
    task = {"task_id": "T2", "department": "sales", "action": "score",
        "entity": "leads", "parameters": {}, "tenant_id": "test-tenant",
        "dependency_outputs": {"T_prev": {"companies": companies}}}
    result = await agent.execute(task)
    assert result["status"] == "completed"
    for lead in result["scored_leads"]:
        assert lead["score_label"] in ["HOT", "WARM", "COLD"]