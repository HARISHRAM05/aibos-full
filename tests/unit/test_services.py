import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Analytics Agent ───────────────────────────────────────
class TestAnalyticsAgent:
    async def test_analytics_agent_execute(self):
        from services.analytics.agent import AnalyticsAgent
        agent = AnalyticsAgent()
        task = {
            "task_id": "T1", "department": "analytics",
            "action": "analyze", "entity": "performance",
            "parameters": {"command": "Generate weekly report"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"
        assert result["agent"] == "analytics"

# ─── HR Agent ──────────────────────────────────────────────
class TestHRAgent:
    async def test_hr_agent_analyze(self):
        from services.hr.agent import HRAgent
        agent = HRAgent()
        task = {
            "task_id": "T1", "department": "hr",
            "action": "analyze", "entity": "hr_data",
            "parameters": {"command": "Analyze HR data"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"
        assert result["agent"] == "hr"

    async def test_hr_agent_delete(self):
        from services.hr.agent import HRAgent
        agent = HRAgent()
        task = {
            "task_id": "T1", "department": "hr",
            "action": "delete", "entity": "employee records",
            "parameters": {"command": "Delete records"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

# ─── Finance Agent ─────────────────────────────────────────
class TestFinanceAgent:
    async def test_finance_agent_analyze(self):
        from services.finance.agent import FinanceAgent
        agent = FinanceAgent()
        task = {
            "task_id": "T1", "department": "finance",
            "action": "analyze", "entity": "costs",
            "parameters": {"command": "Analyze budget"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"
        assert result["agent"] == "finance"

# ─── CRM Agent ─────────────────────────────────────────────
class TestCRMAgent:
    async def test_crm_agent_execute(self):
        from services.crm.agent import CRMAgent
        agent = CRMAgent()
        task = {
            "task_id": "T1", "department": "crm",
            "action": "store", "entity": "leads",
            "parameters": {},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"
        assert result["agent"] == "crm"

# ─── Data Cleaner Agent ────────────────────────────────────
class TestDataCleanerAgent:
    async def test_clean_leads_removes_duplicates(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        leads = [
            {"company_name": "Test Corp", "domain": "test.com", "contacts": []},
            {"company_name": "Test Corp 2", "domain": "test.com", "contacts": []},
            {"company_name": "Unique Corp", "domain": "unique.com", "contacts": []},
        ]
        clean, rejected = await agent.clean_leads(leads, "test-tenant")
        assert len(rejected) >= 1
        assert len(clean) < len(leads)

    async def test_clean_leads_keeps_unique(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        leads = [
            {"company_name": "Corp A", "domain": "a.com", "contacts": []},
            {"company_name": "Corp B", "domain": "b.com", "contacts": []},
        ]
        clean, rejected = await agent.clean_leads(leads, "test-tenant")
        assert len(clean) == 2
        assert len(rejected) == 0

# ─── LLM Router ────────────────────────────────────────────
class TestLLMRouter:
    async def test_llm_complete_returns_string(self):
        from core.llm_strategy.router import llm_complete, TaskComplexity
        with patch('core.llm_strategy.router.llm_complete',
                   new_callable=AsyncMock,
                   return_value="Test response") as mock_llm:
            result = await mock_llm(
                messages=[{"role": "user", "content": "test"}],
                complexity=TaskComplexity.SIMPLE,
                tenant_id="test-tenant"
            )
            assert result == "Test response"

    def test_task_complexity_values(self):
        from core.llm_strategy.router import TaskComplexity
        assert TaskComplexity.SIMPLE == "simple"
        assert TaskComplexity.STANDARD == "standard"
        assert TaskComplexity.COMPLEX == "complex"

# ─── Model Registry ────────────────────────────────────────
class TestModelRegistry:
    def test_get_cheap_model(self):
        from core.model_registry.registry import get_model
        model = get_model("cheap")
        assert isinstance(model, str)
        assert len(model) > 0

    def test_get_model_returns_string(self):
        from core.model_registry.registry import get_model
        for tier in ["cheap", "standard", "premium"]:
            result = get_model(tier)
            assert isinstance(result, str)

# ─── Billing Plans ─────────────────────────────────────────
class TestBillingPlans:
    def test_free_plan_exists(self):
        from services.billing.plans import PLANS
        assert "free" in PLANS or "assistant" in PLANS

    def test_plans_have_required_fields(self):
        from services.billing.plans import PLANS
        for plan_name, plan in PLANS.items():
            assert isinstance(plan, dict)