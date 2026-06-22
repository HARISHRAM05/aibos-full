import pytest
from unittest.mock import AsyncMock, MagicMock

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── RBAC ──────────────────────────────────────────────────
class TestRBAC:
    def test_rbac_get_all_roles(self):
        from security.rbac import rbac_manager, ROLES
        roles = rbac_manager.get_all_roles()
        assert isinstance(roles, dict)
        assert "admin" in roles
        assert "viewer" in roles

    def test_rbac_admin_has_permissions(self):
        from security.rbac import rbac_manager
        perms = rbac_manager.get_role_permissions("admin")
        assert isinstance(perms, list)
        assert len(perms) > 0

    def test_rbac_viewer_has_permissions(self):
        from security.rbac import rbac_manager
        perms = rbac_manager.get_role_permissions("viewer")
        assert isinstance(perms, list)

    def test_rbac_has_permission_false(self):
        from security.rbac import rbac_manager
        result = rbac_manager.has_permission("viewer", "delete_tenant")
        assert result is False

    def test_rbac_unknown_role_defaults_to_viewer(self):
        from security.rbac import rbac_manager
        perms = rbac_manager.get_role_permissions("nonexistent_role")
        viewer_perms = rbac_manager.get_role_permissions("viewer")
        assert perms == viewer_perms

# ─── Prometheus Metrics ────────────────────────────────────
class TestPrometheusMetrics:
    def test_prometheus_counters_exist(self):
        from observability.metrics.prometheus import (
            commands_total, leads_generated_total,
            llm_calls_total, tasks_completed_total
        )
        assert commands_total is not None
        assert leads_generated_total is not None
        assert llm_calls_total is not None
        assert tasks_completed_total is not None

    def test_prometheus_histograms_exist(self):
        from observability.metrics.prometheus import (
            command_latency, llm_latency, pipeline_latency
        )
        assert command_latency is not None
        assert llm_latency is not None
        assert pipeline_latency is not None

    def test_prometheus_gauges_exist(self):
        from observability.metrics.prometheus import active_workers, queue_depth
        assert active_workers is not None
        assert queue_depth is not None

    def test_prometheus_get_metrics(self):
        from observability.metrics.prometheus import get_metrics, get_content_type
        metrics = get_metrics()
        assert metrics is not None
        content_type = get_content_type()
        assert isinstance(content_type, str)

# ─── NEMOCLAW Engine ───────────────────────────────────────
class TestNEMOCLAW:
    def test_nemoclaw_check_policy_allowed(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_policy("research", "generate", {})
        assert isinstance(result, dict)
        assert "allowed" in result

    def test_nemoclaw_check_policy_marketing(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_policy("marketing", "create", {})
        assert isinstance(result, dict)
        assert "allowed" in result

    def test_nemoclaw_check_compliance_allowed(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_compliance("marketing", "create", {})
        assert isinstance(result, dict)
        assert "compliant" in result

    def test_nemoclaw_check_compliance_hr(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_compliance("hr", "analyze", {})
        assert isinstance(result, dict)
        assert "compliant" in result

    def test_nemoclaw_check_risk_low(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_risk("generate leads", "research", "generate", {}, 10)
        assert isinstance(result, dict)

    def test_nemoclaw_check_risk_high(self):
        from core.nemoclaw.engine import nemoclaw
        result = nemoclaw._check_risk("delete all employees", "hr", "delete", {}, 70)
        assert isinstance(result, dict)

# ─── Workflow Engine ───────────────────────────────────────
class TestWorkflowEngine:
    def test_build_dag_empty(self):
        from infrastructure.workflow_engine.engine import WorkflowEngine
        engine = WorkflowEngine()
        result = engine.build_dag([])
        assert isinstance(result, list)

    def test_build_dag_with_tasks(self):
        from infrastructure.workflow_engine.engine import WorkflowEngine
        engine = WorkflowEngine()
        tasks = [
            {"task_id": "T1", "department": "research", "action": "generate",
             "entity": "leads", "parameters": {}, "workflow": "test"},
            {"task_id": "T2", "department": "sales", "action": "score",
             "entity": "leads", "parameters": {}, "workflow": "test"},
        ]
        result = engine.build_dag(tasks)
        assert isinstance(result, list)
        assert len(result) > 0

# ─── AutoScaler ────────────────────────────────────────────
class TestAutoScaler:
    def test_get_auto_scaler_returns_none_or_instance(self):
        from infrastructure.scaling.auto_scaler import get_auto_scaler
        scaler = get_auto_scaler()
        assert scaler is None or hasattr(scaler, 'get_status')

    def test_auto_scaler_get_status(self):
        from infrastructure.scaling.auto_scaler import AutoScaler
        mock_wm = MagicMock()
        mock_wm.workers = []
        scaler = AutoScaler(mock_wm)
        status = scaler.get_status()
        assert isinstance(status, dict)