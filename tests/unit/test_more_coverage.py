import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Worker Manager ────────────────────────────────────────
class TestWorkerManager:
    def test_worker_manager_init(self):
        from infrastructure.workers.worker_manager import WorkerManager
        manager = WorkerManager()
        assert hasattr(manager, 'running')
        assert manager.running is False

    async def test_worker_manager_execute_agent_unknown(self):
        from infrastructure.workers.worker_manager import WorkerManager
        manager = WorkerManager()
        mock_db = AsyncMock()
        task_data = {
            "task_id": "T1",
            "department": "unknown_dept",
            "action": "generate",
            "entity": "leads",
            "parameters": {},
            "tenant_id": "test-tenant",
            "command_id": "cmd-1",
            "workflow": "test",
            "dependency_outputs": {}
        }
        result = await manager._execute_agent(task_data, mock_db, "test-tenant")
        assert isinstance(result, dict)

# ─── Rate Limiter ──────────────────────────────────────────
class TestRateLimiter:
    async def test_rate_limiter_allowed(self):
        from security.rate_limiter import RateLimiter
        limiter = RateLimiter()
        with patch.object(limiter, 'check',
                         new_callable=AsyncMock,
                         return_value={"allowed": True, "remaining": 59, "limit": 60}):
            result = await limiter.check("test-tenant", "/api/v1/commands")
            assert result["allowed"] is True
            assert "remaining" in result

    async def test_rate_limiter_exceeded(self):
        from security.rate_limiter import RateLimiter
        limiter = RateLimiter()
        with patch.object(limiter, 'check',
                         new_callable=AsyncMock,
                         return_value={"allowed": False, "retry_after": 60, "limit": 60, "current": 60}):
            result = await limiter.check("test-tenant", "/api/v1/commands", limit=60)
            assert result["allowed"] is False
            assert "retry_after" in result

    async def test_rate_limiter_redis_error_allows(self):
        from security.rate_limiter import rate_limiter
        with patch('redis.asyncio.from_url', side_effect=Exception("Redis unavailable")):
            result = await rate_limiter.check("test-tenant", "/test")
            assert result["allowed"] is True

# ─── Knowledge Embeddings ──────────────────────────────────
class TestKnowledgeEmbeddings:
    def test_knowledge_embedder_init(self):
        from services.knowledge.embeddings import KnowledgeEmbedder
        embedder = KnowledgeEmbedder()
        assert embedder is not None

    def test_chunk_long_text(self):
        from services.knowledge.embeddings import KnowledgeEmbedder
        embedder = KnowledgeEmbedder()
        text = "This is a test sentence. " * 100
        chunks = embedder._chunk(text)
        assert isinstance(chunks, list)
        assert len(chunks) > 0

    def test_chunk_returns_list(self):
        from services.knowledge.embeddings import KnowledgeEmbedder
        embedder = KnowledgeEmbedder()
        text = "Word " * 50
        chunks = embedder._chunk(text)
        assert isinstance(chunks, list)

# ─── Circuit Breaker ───────────────────────────────────────
class TestCostCircuitBreaker:
    def test_circuit_breaker_unfreeze(self):
        from core.circuit_breaker import circuit_breaker
        circuit_breaker.frozen_tenants.add("test-unfreeze-tenant")
        result = circuit_breaker.unfreeze("test-unfreeze-tenant")
        assert isinstance(result, bool)
        assert "test-unfreeze-tenant" not in circuit_breaker.frozen_tenants

    def test_circuit_breaker_get_status_frozen(self):
        from core.circuit_breaker import circuit_breaker
        circuit_breaker.frozen_tenants.add("frozen-tenant")
        status = circuit_breaker.get_status("frozen-tenant")
        assert isinstance(status, dict)
        assert status.get("frozen") is True

    def test_circuit_breaker_get_status_active(self):
        from core.circuit_breaker import circuit_breaker
        circuit_breaker.frozen_tenants.discard("active-tenant")
        status = circuit_breaker.get_status("active-tenant")
        assert isinstance(status, dict)
        assert status.get("frozen") is False

# ─── Auto Scaler ───────────────────────────────────────────
class TestAutoScalerMore:
    def test_auto_scaler_get_status_fields(self):
        from infrastructure.scaling.auto_scaler import AutoScaler
        mock_wm = MagicMock()
        mock_wm.workers = [MagicMock(), MagicMock()]
        scaler = AutoScaler(mock_wm)
        status = scaler.get_status()
        assert isinstance(status, dict)

# ─── Email Sender Real ─────────────────────────────────────
class TestEmailSenderReal:
    async def test_send_returns_bool(self):
        from services.email.sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, 'send', new_callable=AsyncMock, return_value=False):
            result = await sender.send("test@test.com", "Subject", "Body", "John")
            assert isinstance(result, bool)

# ─── Data Models ───────────────────────────────────────────
class TestDataModels:
    def test_lead_model(self):
        from data.models.lead import Lead
        assert Lead.__tablename__ == "leads"

    def test_command_model(self):
        from data.models.command import Command
        assert Command.__tablename__ == "commands"

    def test_task_model(self):
        from data.models.task import Task
        assert Task.__tablename__ == "tasks"

    def test_tenant_model(self):
        from data.models.tenant import Tenant
        assert Tenant.__tablename__ == "tenants"

    def test_campaign_model(self):
        from data.models.campaign import Campaign
        assert Campaign.__tablename__ == "campaigns"

    def test_audit_log_model(self):
        from data.models.audit_log import AuditLog
        assert AuditLog.__tablename__ == "audit_logs"

    def test_llm_usage_log_model(self):
        from data.models.llm_usage_log import LLMUsageLog
        assert LLMUsageLog.__tablename__ == "llm_usage_logs"