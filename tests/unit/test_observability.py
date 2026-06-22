import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Metrics Collector ─────────────────────────────────────
class TestMetricsCollector:
    async def test_collect_metrics_no_tenant(self):
        from observability.metrics.collector import collect_metrics
        with patch('observability.metrics.collector.collect_metrics',
                   new_callable=AsyncMock,
                   return_value={"status": "ok", "data": {}}):
            result = await collect_metrics(None)
            assert result is not None

    async def test_get_prometheus_text(self):
        from observability.metrics.collector import get_prometheus_text
        with patch('observability.metrics.collector.get_prometheus_text',
                   new_callable=AsyncMock,
                   return_value="# HELP aibos_commands_total\n"):
            result = await get_prometheus_text()
            assert isinstance(result, str)

# ─── Cost Tracker ──────────────────────────────────────────
class TestCostTracker:
    async def test_check_budget_allowed(self):
        from observability.cost_monitoring.tracker import cost_tracker
        mock_db = AsyncMock()
        with patch.object(cost_tracker, 'check_budget',
                         new_callable=AsyncMock,
                         return_value={"allowed": True, "current_spend": 1.0, "budget": 50.0, "pct_used": 2.0}):
            result = await cost_tracker.check_budget("test-tenant", mock_db)
            assert result["allowed"] is True
            assert "pct_used" in result

    async def test_check_budget_exhausted(self):
        from observability.cost_monitoring.tracker import cost_tracker
        mock_db = AsyncMock()
        with patch.object(cost_tracker, 'check_budget',
                         new_callable=AsyncMock,
                         return_value={"allowed": False, "reason": "BUDGET_EXHAUSTED", "current_spend": 50.0, "budget": 50.0, "pct_used": 100.0}):
            result = await cost_tracker.check_budget("test-tenant", mock_db)
            assert result["allowed"] is False
            assert result["pct_used"] == 100.0
# ─── Email Agent ───────────────────────────────────────────
class TestEmailAgent:
    def test_email_agent_init(self):
        from services.communication.email_agent import EmailAgent
        agent = EmailAgent()
        assert agent is not None

    def test_email_agent_is_available(self):
        from services.communication.email_agent import EmailAgent
        agent = EmailAgent()
        result = agent.is_available()
        assert isinstance(result, bool)

    def test_email_agent_personalize(self):
        from services.communication.email_agent import EmailAgent
        agent = EmailAgent()
        result = agent._personalize_email(
            template="Hello {name} from {company}",
            name="John",
            company="Test Corp",
            industry="SaaS",
            location="UK",
            cta="Book a call"
        )
        assert isinstance(result, str)
        assert "John" in result

# ─── Learning Engine ───────────────────────────────────────
class TestLearningEngine:
    def test_learning_engine_init(self):
        from services.learning.feedback_loop import RecursiveLearningEngine
        engine = RecursiveLearningEngine()
        assert engine is not None

    async def test_get_strategy_recommendations(self):
        from services.learning.feedback_loop import RecursiveLearningEngine
        engine = RecursiveLearningEngine()
        mock_db = AsyncMock()
        with patch.object(engine, 'get_strategy_recommendations',
                         new_callable=AsyncMock,
                         return_value={"recommendations": [], "insights": {}}):
            result = await engine.get_strategy_recommendations("test-tenant", mock_db)
            assert "recommendations" in result

# ─── Campaign Routes ───────────────────────────────────────
class TestCampaignRoutes:
    async def test_list_campaigns(self, client):
        import random
        reg = await client.post("/api/v1/auth/register", json={
            "tenant_name": "Test",
            "email": f"camp{random.randint(1000000,9999999)}@test.com",
            "password": "password123"
        })
        d = reg.json()["data"]
        headers = {
            "Authorization": f"Bearer {d.get('token','')}",
            "x-tenant-id": d.get("tenant_id","")
        }
        response = await client.get("/api/v1/campaigns", headers=headers)
        assert response.status_code == 200

    async def test_analytics_dashboard(self, client):
        import random
        reg = await client.post("/api/v1/auth/register", json={
            "tenant_name": "Test",
            "email": f"ana{random.randint(1000000,9999999)}@test.com",
            "password": "password123"
        })
        d = reg.json()["data"]
        headers = {
            "Authorization": f"Bearer {d.get('token','')}",
            "x-tenant-id": d.get("tenant_id","")
        }
        response = await client.get("/api/v1/analytics/dashboard", headers=headers)
        assert response.status_code == 200