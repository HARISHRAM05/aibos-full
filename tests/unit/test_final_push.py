import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Intent Classifier Coverage ────────────────────────────
class TestIntentClassifierCoverage:
    def test_classify_hr_command(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.classify("Update salary of John")
        assert isinstance(result, dict)
        assert "intent" in result

    def test_classify_finance_command(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.classify("Analyze budget and costs")
        assert isinstance(result, dict)

    def test_classify_analytics_command(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.classify("Generate weekly performance report")
        assert isinstance(result, dict)

    def test_classify_delete_command(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.classify("Delete all employee records")
        assert isinstance(result, dict)

    def test_match_simple_intent(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier._match_simple_intent("generate leads for SaaS")
        assert isinstance(result, dict)

    def test_should_use_llm_complex(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.should_use_llm("do something complex and unusual")
        assert isinstance(result, bool)

# ─── Research Agent Coverage ───────────────────────────────
class TestResearchAgentCoverage:
    async def test_research_agent_with_location(self):
        from services.research.agent import ResearchAgent
        agent = ResearchAgent()
        task = {
            "task_id": "T1", "department": "research",
            "action": "generate", "entity": "leads",
            "parameters": {"industry": "fintech", "location": "India", "quantity": 3},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

    async def test_research_agent_healthcare(self):
        from services.research.agent import ResearchAgent
        agent = ResearchAgent()
        task = {
            "task_id": "T1", "department": "research",
            "action": "generate", "entity": "leads",
            "parameters": {"industry": "healthcare", "location": "USA", "quantity": 3},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"
        assert "companies" in result

# ─── Data Cleaner Coverage ─────────────────────────────────
class TestDataCleanerCoverage:
    async def test_clean_leads_with_contacts(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        leads = [
            {"company_name": "Test Corp", "domain": "test.com",
             "contacts": [{"name": "John", "email": "john@test.com", "role": "CEO"}]},
            {"company_name": "Another Corp", "domain": "another.com",
             "contacts": [{"name": "Jane", "email": "jane@another.com", "role": "CTO"}]},
        ]
        clean, rejected = await agent.clean_leads(leads, "test-tenant")
        assert isinstance(clean, list)
        assert isinstance(rejected, list)

    async def test_clean_leads_with_invalid_email(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        leads = [
            {"company_name": "Test Corp", "domain": "test.com",
             "contacts": [{"name": "John", "email": "not-an-email", "role": "CEO"}]},
        ]
        clean, rejected = await agent.clean_leads(leads, "test-tenant")
        assert isinstance(clean, list)

    def test_clean_domain(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        result = agent._clean_domain("https://www.test.com/page")
        assert "test.com" in result

    def test_clean_email(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        result = agent._clean_email("  John@Test.COM  ")
        assert result == "john@test.com"

    def test_is_valid_email(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        result1 = agent._is_valid_email("valid@test.com")
        result2 = agent._is_valid_email("not-valid")
        assert isinstance(result1, bool)
        assert isinstance(result2, bool)

    def test_normalize_industry(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        result = agent._normalize_industry("fin-tech")
        assert isinstance(result, str)

    def test_normalize_location(self):
        from services.data_cleaner.agent import DataCleanerAgent
        agent = DataCleanerAgent()
        result = agent._normalize_location("  united kingdom  ")
        assert isinstance(result, str)

# ─── NEMOCLAW Final Coverage ───────────────────────────────
class TestNEMOCLAWFinal:
    async def test_evaluate_multiple_tasks(self):
        from core.nemoclaw.engine import nemoclaw
        tasks = [
            {"task_id": "T1", "department": "research", "action": "generate",
             "entity": "leads", "parameters": {"quantity": 10}, "risk_score": 5},
            {"task_id": "T2", "department": "sales", "action": "score",
             "entity": "leads", "parameters": {}, "risk_score": 5},
        ]
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1.0
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await nemoclaw.evaluate("Generate and score leads", tasks, "test-tenant", mock_db)
        assert isinstance(result, dict)

    def test_check_policy_email_cold(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_policy("marketing", "email", {"score_label": "COLD"})
        assert isinstance(result, dict)
        assert "allowed" in result

    def test_check_compliance_pii(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_compliance("hr", "export", {
            "employee_name": "John", "ssn": "123-45-6789"
        })
        assert isinstance(result, dict)
        assert "compliant" in result

# ─── Error Recovery with Stuck Tasks ──────────────────────
class TestErrorRecoveryStuck:
    async def test_recover_with_stuck_task(self):
        from infrastructure.workers.error_recovery import ErrorRecovery
        recovery = ErrorRecovery()
        mock_db = AsyncMock()
        mock_task = MagicMock()
        mock_task.task_id = "T1"
        mock_task.retry_count = 0
        mock_task.id = "task-id-1"
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_task]
        mock_db.execute = AsyncMock(return_value=mock_result)
        mock_db.commit = AsyncMock()
        result = await recovery.recover_incomplete_commands("test-tenant", mock_db)
        assert result >= 0

# ─── HR Agent more paths ────────────────────────────────────
class TestHRAgentMorePaths:
    async def test_hr_agent_fire(self):
        from services.hr.agent import HRAgent
        agent = HRAgent()
        task = {
            "task_id": "T1", "department": "hr",
            "action": "fire", "entity": "employee",
            "parameters": {"command": "Fire John"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

    async def test_hr_agent_list(self):
        from services.hr.agent import HRAgent
        agent = HRAgent()
        task = {
            "task_id": "T1", "department": "hr",
            "action": "list", "entity": "employees",
            "parameters": {"command": "List all employees"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"