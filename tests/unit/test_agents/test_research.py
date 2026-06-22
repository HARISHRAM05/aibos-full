import pytest
from services.research.agent import ResearchAgent

pytestmark = pytest.mark.asyncio(loop_scope="session")

async def test_research_agent_generates_companies():
    agent = ResearchAgent()
    task = {"task_id": "T1", "department": "research", "action": "generate",
        "entity": "leads", "parameters": {"industry": "SaaS", "location": "UK", "quantity": 5},
        "tenant_id": "test-tenant"}
    result = await agent.execute(task)
    assert result["status"] == "completed"
    assert len(result["companies"]) > 0

async def test_research_agent_respects_quantity():
    agent = ResearchAgent()
    task = {"task_id": "T1", "department": "research", "action": "generate",
        "entity": "leads", "parameters": {"industry": "FinTech", "location": "India", "quantity": 10},
        "tenant_id": "test-tenant"}
    result = await agent.execute(task)
    assert result["companies_found"] <= 10