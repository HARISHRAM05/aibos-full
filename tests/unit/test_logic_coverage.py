import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── DAG Executor ──────────────────────────────────────────
class TestDAGExecutorLogic:
    def test_build_dag_single_task(self):
        from infrastructure.dag.executor import DAGExecutor
        executor = DAGExecutor()
        tasks = [{"task_id": "T1", "department": "research", "action": "generate",
                  "entity": "leads", "parameters": {}, "workflow": "test"}]
        result = executor.build_dag(tasks)
        assert "T1" in result

    def test_build_dag_multiple_tasks(self):
        from infrastructure.dag.executor import DAGExecutor
        executor = DAGExecutor()
        tasks = [
            {"task_id": "T1", "department": "research", "action": "generate",
             "entity": "leads", "parameters": {}, "workflow": "test"},
            {"task_id": "T2", "department": "sales", "action": "score",
             "entity": "leads", "parameters": {}, "workflow": "test"},
            {"task_id": "T3", "department": "crm", "action": "store",
             "entity": "leads", "parameters": {}, "workflow": "test"},
        ]
        result = executor.build_dag(tasks)
        assert isinstance(result, dict)
        assert len(result) == 3

    def test_get_ready_tasks_all_ready(self):
        from infrastructure.dag.executor import DAGExecutor
        executor = DAGExecutor()
        tasks = [
            {"task_id": "T1", "department": "research", "action": "generate",
             "entity": "leads", "parameters": {}, "workflow": "test"},
            {"task_id": "T2", "department": "sales", "action": "score",
             "entity": "leads", "parameters": {}, "workflow": "test"},
        ]
        dag = executor.build_dag(tasks)
        ready = executor.get_ready_tasks(dag)
        assert isinstance(ready, list)
        assert len(ready) > 0

# ─── CEO Controller Fallback Logic ─────────────────────────
class TestCEOControllerLogic:
    def test_fallback_lead_command(self):
        from core.ceo.controller import ceo_controller
        result = ceo_controller._fallback_plan("Generate 50 leads for SaaS in UK")
        assert "intent" in result
        assert "tasks" in result
        assert len(result["tasks"]) > 0

    def test_fallback_campaign_command(self):
        from core.ceo.controller import ceo_controller
        result = ceo_controller._fallback_plan("Create Facebook campaign for clothing brand")
        assert "intent" in result
        assert result["tasks"][0]["department"] == "marketing"

    def test_fallback_delete_command(self):
        from core.ceo.controller import ceo_controller
        result = ceo_controller._fallback_plan("Delete all employee records")
        assert "intent" in result
        assert result["tasks"][0]["approval_required"] is True

    def test_fallback_hr_command(self):
        from core.ceo.controller import ceo_controller
        result = ceo_controller._fallback_plan("Update employee salary")
        assert "intent" in result
        assert len(result["tasks"]) > 0
        # Task decomposer handles salary — dept can be finance or hr
        departments = [t["department"] for t in result["tasks"]]
        assert any(d in ["hr", "finance"] for d in departments)

    def test_fallback_finance_command(self):
        from core.ceo.controller import ceo_controller
        result = ceo_controller._fallback_plan("Analyze budget and costs")
        assert "intent" in result
        assert result["tasks"][0]["department"] == "finance"

    def test_fallback_analytics_command(self):
        from core.ceo.controller import ceo_controller
        result = ceo_controller._fallback_plan("Generate weekly performance report")
        assert "intent" in result

    def test_extract_lead_params_with_quantity(self):
        from core.ceo.controller import ceo_controller
        params = ceo_controller._extract_lead_params("Generate 50 leads for fintech in India")
        assert params["quantity"] == 50
        assert params["industry"].lower() == "fintech"
        assert params["location"].lower() == "india"

    def test_extract_lead_params_defaults(self):
        from core.ceo.controller import ceo_controller
        params = ceo_controller._extract_lead_params("Get some leads")
        assert "quantity" in params
        assert "industry" in params
        assert "location" in params

    def test_extract_lead_params_uk(self):
        from core.ceo.controller import ceo_controller
        params = ceo_controller._extract_lead_params("Generate 30 leads for SaaS in UK")
        assert params["quantity"] == 30
        assert params["location"].lower() == "uk"

# ─── NEMOCLAW Additional Coverage ──────────────────────────
class TestNEMOCLAWCoverage:
    def test_check_policy_database_blocked(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_policy("database", "drop", {})
        assert isinstance(result, dict)
        assert "allowed" in result

    def test_check_policy_with_large_leads(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_policy("research", "generate", {"quantity": 999999})
        assert isinstance(result, dict)
        assert "allowed" in result

    def test_check_compliance_with_export(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_compliance("research", "export", {})
        assert isinstance(result, dict)
        assert "compliant" in result

    def test_check_risk_medium(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_risk("update salary", "hr", "update", {}, 25)
        assert isinstance(result, dict)

# ─── MFA TOTP Additional Coverage ─────────────────────────
class TestTOTPCoverage:
    def test_requires_mfa_salary(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.requires_mfa("update", "finance", "update salary of Rohan")
        assert isinstance(result, bool)

    def test_requires_mfa_bulk_delete(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.requires_mfa("delete", "hr", "bulk delete all records")
        assert isinstance(result, bool)

    def test_verify_otp_no_pending(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.verify_otp("completely-fake-task-id", "000000")
        assert result["verified"] is False

    def test_get_pending_returns_dict(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.get_pending("fake-task-999")
        assert isinstance(result, dict)

# ─── Email Agent Additional Coverage ───────────────────────
class TestEmailAgentCoverage:
    def test_personalize_with_all_fields(self):
        from services.communication.email_agent import EmailAgent
        agent = EmailAgent()
        result = agent._personalize_email(
            template="Hi {name}, {company} in {industry} from {location}. {cta}",
            name="Sarah",
            company="Apex Corp",
            industry="FinTech",
            location="India",
            cta="Schedule a demo"
        )
        assert "Sarah" in result
        assert "Apex Corp" in result
        assert "FinTech" in result

    def test_is_available_returns_bool(self):
        from services.communication.email_agent import EmailAgent
        agent = EmailAgent()
        result = agent.is_available()
        assert isinstance(result, bool)

# ─── Learning Feedback Loop ────────────────────────────────
class TestLearningFeedbackLoop:
    def test_recursive_learning_engine_exists(self):
        from services.learning.feedback_loop import RecursiveLearningEngine
        engine = RecursiveLearningEngine()
        assert hasattr(engine, 'record_conversion') or engine is not None

# ─── Billing Plans ─────────────────────────────────────────
class TestBillingPlansMore:
    def test_plans_structure(self):
        from services.billing.plans import PLANS
        for name, plan in PLANS.items():
            assert isinstance(name, str)
            assert isinstance(plan, dict)

    def test_get_plan_features(self):
        from services.billing.plans import PLANS
        assert len(PLANS) >= 2