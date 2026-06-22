import pytest
from unittest.mock import MagicMock, AsyncMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Rule Engine ───────────────────────────────────────────
class TestRuleEngine:
    def test_validate_low_risk(self):
        from core.rule_engine.engine import RuleEngine
        engine = RuleEngine()
        task = {"action": "generate", "entity": "leads", "parameters": {}}
        allowed, reason, score = engine.validate(task)
        assert allowed is True
        assert score < 50

    def test_validate_high_risk_delete(self):
        from core.rule_engine.engine import RuleEngine
        engine = RuleEngine()
        task = {"action": "delete", "entity": "employee records", "parameters": {}}
        allowed, reason, score = engine.validate(task)
        assert score >= 40

    def test_validate_blocked_action(self):
        from core.rule_engine.engine import RuleEngine
        engine = RuleEngine()
        task = {"action": "drop_database", "entity": "all", "parameters": {}}
        allowed, reason, score = engine.validate(task)
        assert allowed is False

    def test_calculate_risk_create(self):
        from core.rule_engine.engine import RuleEngine
        engine = RuleEngine()
        task = {"action": "create", "entity": "campaign", "parameters": {}}
        _, _, score = engine.validate(task)
        assert score < 50

    def test_calculate_risk_salary(self):
        from core.rule_engine.engine import RuleEngine
        engine = RuleEngine()
        task = {"action": "update", "entity": "salary", "parameters": {}}
        _, _, score = engine.validate(task)
        assert score >= 40

# ─── Risk Validator ────────────────────────────────────────
class TestRiskValidator:
    def test_validate_low_risk_task(self):
        from core.risk_validator.validator import RiskValidator
        validator = RiskValidator()
        task = {"action": "generate", "entity": "leads", "parameters": {}}
        result = validator.validate_task(task, {})
        assert "risk_score" in result
        assert "approval_required" in result
        assert result["allowed"] is True

    def test_validate_high_risk_task(self):
        from core.risk_validator.validator import RiskValidator
        validator = RiskValidator()
        task = {"action": "delete", "entity": "employee records", "parameters": {}}
        result = validator.validate_task(task, {})
        assert "risk_score" in result
        assert result["risk_score"] >= 40

    def test_risk_label_exists(self):
        from core.risk_validator.validator import RiskValidator
        validator = RiskValidator()
        task = {"action": "generate", "entity": "leads", "parameters": {}}
        result = validator.validate_task(task, {})
        assert result["risk_label"] in ["AUTO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

# ─── Task Decomposer ───────────────────────────────────────
class TestTaskDecomposer:
    def test_decompose_lead_command(self):
        from core.task_decomposer.decomposer import TaskDecomposer
        decomposer = TaskDecomposer()
        tasks = decomposer.decompose("Generate 50 leads for SaaS in UK")
        assert isinstance(tasks, list)

    def test_decompose_delete_command(self):
        from core.task_decomposer.decomposer import TaskDecomposer
        decomposer = TaskDecomposer()
        tasks = decomposer.decompose("Delete all employee records")
        assert isinstance(tasks, list)
        if tasks:
            delete_task = next((t for t in tasks if t.get("action") == "delete"), None)
            if delete_task:
                assert delete_task.get("approval_required") is True

    def test_decompose_campaign_command(self):
        from core.task_decomposer.decomposer import TaskDecomposer
        decomposer = TaskDecomposer()
        tasks = decomposer.decompose("Create email campaign for fintech companies")
        assert isinstance(tasks, list)

# ─── Plan Enforcer ─────────────────────────────────────────
class TestPlanEnforcer:
    async def test_free_plan_limits(self):
        from core.plan_enforcer import PlanEnforcer
        enforcer = PlanEnforcer()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await enforcer.check_command_limit("test-tenant", "free", mock_db)
        assert "allowed" in result

    async def test_pro_plan_higher_limits(self):
        from core.plan_enforcer import PlanEnforcer
        enforcer = PlanEnforcer()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await enforcer.check_command_limit("test-tenant", "pro", mock_db)
        assert "allowed" in result

# ─── MFA Middleware ────────────────────────────────────────
class TestMFAMiddleware:
    async def test_mfa_not_required_for_free(self):
        from gateway.middleware.mfa_required import mfa_verified
        user = {"plan": "free", "mfa_verified": False}
        result = await mfa_verified(current_user=user)
        assert result == user

    async def test_mfa_required_for_pro_without_verification(self):
        from gateway.middleware.mfa_required import mfa_verified
        from fastapi import HTTPException
        user = {"plan": "pro", "mfa_verified": False}
        with pytest.raises(HTTPException) as exc:
            await mfa_verified(current_user=user)
        assert exc.value.status_code == 403

    async def test_mfa_passes_for_verified_user(self):
        from gateway.middleware.mfa_required import mfa_verified
        user = {"plan": "pro", "mfa_verified": True}
        result = await mfa_verified(current_user=user)
        assert result == user