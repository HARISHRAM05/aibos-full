import pytest
from datetime import datetime
import uuid

# ─── Base Schema ───────────────────────────────────────────
class TestBaseSchema:
    def test_api_envelope_ok(self):
        from shared.schemas.base import APIEnvelope
        result = APIEnvelope.ok({"key": "value"})
        assert result.success is True
        assert result.data["key"] == "value"

    def test_api_envelope_fail(self):
        from shared.schemas.base import APIEnvelope
        result = APIEnvelope.fail("ERROR_CODE", "Something went wrong")
        assert result.success is False
        assert result.error["message"] == "Something went wrong"

    def test_api_envelope_has_meta(self):
        from shared.schemas.base import APIEnvelope
        result = APIEnvelope.ok({})
        assert result.meta is not None
        assert "timestamp" in result.meta
        assert "version" in result.meta

    def test_paginated_response(self):
        from shared.schemas.base import PaginatedResponse
        response = PaginatedResponse(
            items=["a", "b", "c"],
            total=3,
            page=1,
            page_size=10,
            total_pages=1
        )
        assert response.total == 3
        assert response.page == 1

# ─── Command Schema ─────────────────────────────────────────
class TestCommandSchema:
    def test_command_priority_enum(self):
        from shared.schemas.command import CommandPriority
        assert CommandPriority.LOW == "low"
        assert CommandPriority.MEDIUM == "medium"
        assert CommandPriority.HIGH == "high"

    def test_command_status_enum(self):
        from shared.schemas.command import CommandStatus
        assert CommandStatus.COMPLETED == "completed"
        assert CommandStatus.FAILED == "failed"

    def test_ucl_task_fields(self):
        from shared.schemas.command import UCLTask
        task = UCLTask(
            task_id="T1",
            department="research",
            action="generate",
            entity="leads",
            parameters={},
            workflow="test",
            approval_required=False
        )
        assert task.task_id == "T1"
        assert task.department == "research"
        assert task.approval_required is False

    def test_ucl_payload_valid(self):
        from shared.schemas.command import UCLPayload, UCLTask
        payload = UCLPayload(
            command_id=str(uuid.uuid4()),
            tenant_id=str(uuid.uuid4()),
            intent="generate leads",
            tasks=[UCLTask(
                task_id="T1",
                department="research",
                action="generate",
                entity="leads",
                parameters={},
                workflow="test"
            )],
            schema_valid=True
        )
        assert payload.intent == "generate leads"
        assert len(payload.tasks) == 1

# ─── Lead Schema ───────────────────────────────────────────
class TestLeadSchema:
    def test_lead_score_enum(self):
        from shared.schemas.lead import LeadScore
        assert LeadScore.HOT == "HOT"
        assert LeadScore.WARM == "WARM"
        assert LeadScore.COLD == "COLD"

    def test_contact_schema_valid(self):
        from shared.schemas.lead import ContactSchema
        contact = ContactSchema(
            name="John Doe",
            email="john@test.com",
            role="CEO"
        )
        assert contact.name == "John Doe"
        assert contact.role == "CEO"

    def test_lead_update_valid(self):
        from shared.schemas.lead import LeadUpdate, LeadScore
        update = LeadUpdate(score=8, score_label=LeadScore.HOT)
        assert update.score == 8
        assert update.score_label == LeadScore.HOT

# ─── Tenant Schema ─────────────────────────────────────────
class TestTenantSchema:
    def test_tenant_create_valid(self):
        from shared.schemas.tenant import TenantCreate
        req = TenantCreate(name="My Business", plan="free")
        assert req.name == "My Business"
        assert req.plan == "free"

    def test_tenant_config_valid(self):
        from shared.schemas.tenant import TenantConfig
        config = TenantConfig(
            cost_budget_usd=50.0,
            cost_warn_pct=80,
            cost_block_on_exhaust=True
        )
        assert config.cost_budget_usd == 50.0

# ─── Task Schema ───────────────────────────────────────────
class TestTaskSchema:
    def test_task_status_enum(self):
        from shared.schemas.task import TaskStatus
        assert TaskStatus.QUEUED == "queued"
        assert TaskStatus.COMPLETED == "completed"
        assert TaskStatus.FAILED == "failed"
        assert TaskStatus.PENDING_APPROVAL == "pending_approval"

    def test_worker_type_enum(self):
        from shared.schemas.task import WorkerType
        assert WorkerType.CPU == "cpu"
        assert WorkerType.IO == "io"

    def test_task_create_valid(self):
        from shared.schemas.task import TaskCreate, WorkerType
        task = TaskCreate(
            command_id=str(uuid.uuid4()),
            tenant_id=str(uuid.uuid4()),
            task_id="T1",
            department="research",
            action="generate",
            entity="leads",
            parameters={},
            workflow="test",
            approval_required=False,
            worker_type=WorkerType.CPU
        )
        assert task.task_id == "T1"
        assert task.department == "research"

# ─── Settings ──────────────────────────────────────────────
class TestSettings:
    def test_settings_loaded(self):
        from configs.env.settings import settings
        assert settings.APP_NAME == "AI-BOS"
        assert settings.API_PREFIX == "/api/v1"
        assert settings.JWT_EXPIRY_HOURS > 0

    def test_settings_database_url(self):
        from configs.env.settings import settings
        assert "postgresql" in settings.DATABASE_URL

    def test_settings_redis_url(self):
        from configs.env.settings import settings
        assert "redis" in settings.REDIS_URL

    def test_settings_environment(self):
        from configs.env.settings import settings
        assert settings.ENVIRONMENT in ["development", "production", "dev", "prod"]

    def test_settings_clear_queue_on_start(self):
        from configs.env.settings import settings
        assert isinstance(settings.CLEAR_QUEUE_ON_START, bool)

    def test_settings_metrics_token(self):
        from configs.env.settings import settings
        assert hasattr(settings, 'METRICS_SECRET_TOKEN')

# ─── Logger ────────────────────────────────────────────────
class TestLogger:
    def test_get_logger(self):
        from observability.logging.logger import get_logger
        logger = get_logger("test")
        assert logger is not None

    def test_logger_has_methods(self):
        from observability.logging.logger import get_logger
        logger = get_logger("test")
        assert hasattr(logger, 'info')
        assert hasattr(logger, 'error')
        assert hasattr(logger, 'warning')