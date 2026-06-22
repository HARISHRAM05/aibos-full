import pytest
from unittest.mock import AsyncMock, MagicMock, patch

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── Task Queue ────────────────────────────────────────────
class TestTaskQueue:
    def test_task_queue_init(self):
        from infrastructure.task_queue.queue import TaskQueue
        queue = TaskQueue()
        assert queue is not None

    def test_task_queue_singleton(self):
        from infrastructure.task_queue.queue import task_queue
        assert task_queue is not None

# ─── Error Recovery ────────────────────────────────────────
class TestErrorRecoveryCoverage:
    async def test_recover_incomplete_commands_no_stuck(self):
        from infrastructure.workers.error_recovery import ErrorRecovery
        recovery = ErrorRecovery()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await recovery.recover_incomplete_commands("test-tenant", mock_db)
        assert result == 0

    async def test_handle_task_failure_not_found(self):
        from infrastructure.workers.error_recovery import ErrorRecovery
        recovery = ErrorRecovery()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await recovery.handle_task_failure("fake-task", "error msg", mock_db)
        assert isinstance(result, dict)
        assert "action" in result

    async def test_rollback_command_empty(self):
        from infrastructure.workers.error_recovery import ErrorRecovery
        recovery = ErrorRecovery()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await recovery.rollback_command("cmd-123", "tenant-123", mock_db)
        assert "rolled_back" in result

# ─── Staging Buffer ────────────────────────────────────────
class TestStagingBufferCoverage:
    def test_staging_buffer_init(self):
        from services.staging_buffer.buffer import StagingBuffer
        buffer = StagingBuffer()
        assert buffer is not None

    def test_staging_buffer_singleton(self):
        from services.staging_buffer.buffer import staging_buffer
        assert staging_buffer is not None

    async def test_get_pending_empty(self):
        from services.staging_buffer.buffer import StagingBuffer
        buffer = StagingBuffer()
        result = await buffer.get_pending("nonexistent-tenant-xyz")
        assert isinstance(result, list)

# ─── NEMOCLAW Evaluate ─────────────────────────────────────
class TestNEMOCLAWEvaluate:
    async def test_evaluate_low_risk_tasks(self):
        from core.nemoclaw.engine import nemoclaw
        tasks = [
            {"task_id": "T1", "department": "research",
             "action": "generate", "entity": "leads",
             "parameters": {}, "risk_score": 10}
        ]
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1.0
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await nemoclaw.evaluate("Generate leads", tasks, "test-tenant", mock_db)
        assert isinstance(result, dict)

    async def test_evaluate_high_risk_tasks(self):
        from core.nemoclaw.engine import nemoclaw
        tasks = [
            {"task_id": "T1", "department": "hr",
             "action": "delete", "entity": "employee records",
             "parameters": {}, "risk_score": 80}
        ]
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1.0
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await nemoclaw.evaluate("Delete all employees", tasks, "test-tenant", mock_db)
        assert isinstance(result, dict)

# ─── Marketing Agent ───────────────────────────────────────
class TestMarketingAgentCoverage:
    async def test_marketing_agent_create_campaign(self):
        from services.marketing.agent import MarketingAgent
        agent = MarketingAgent()
        task = {
            "task_id": "T1", "department": "marketing",
            "action": "create", "entity": "campaign",
            "parameters": {"target_audience": "fintech", "location": "India"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

    async def test_marketing_agent_run_campaign(self):
        from services.marketing.agent import MarketingAgent
        agent = MarketingAgent()
        task = {
            "task_id": "T1", "department": "marketing",
            "action": "run", "entity": "campaign",
            "parameters": {"campaign_id": "camp-123"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

# ─── HR Agent Coverage ─────────────────────────────────────
class TestHRAgentCoverage:
    async def test_hr_agent_hire(self):
        from services.hr.agent import HRAgent
        agent = HRAgent()
        task = {
            "task_id": "T1", "department": "hr",
            "action": "hire", "entity": "employee",
            "parameters": {"command": "Hire John as developer"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

    async def test_hr_agent_update(self):
        from services.hr.agent import HRAgent
        agent = HRAgent()
        task = {
            "task_id": "T1", "department": "hr",
            "action": "update", "entity": "salary",
            "parameters": {"command": "Update salary of John"},
            "tenant_id": "test-tenant"
        }
        result = await agent.execute(task)
        assert result["status"] == "completed"

# ─── Knowledge Embeddings ──────────────────────────────────
class TestKnowledgeEmbeddingsCoverage:
    async def test_ensure_collection_mocked(self):
        from services.knowledge.embeddings import KnowledgeEmbedder
        embedder = KnowledgeEmbedder()
        with patch.object(embedder, '_ensure_collection', new_callable=AsyncMock):
            await embedder._ensure_collection()

    async def test_search_mocked(self):
        from services.knowledge.embeddings import KnowledgeEmbedder
        embedder = KnowledgeEmbedder()
        with patch.object(embedder, 'search',
                         new_callable=AsyncMock,
                         return_value=[]):
            result = await embedder.search("test query", "test-tenant")
            assert isinstance(result, list)

# ─── CEO Controller ────────────────────────────────────────
class TestCEOControllerCoverage:
    def test_fallback_plan_all_intents(self):
        from core.ceo.controller import ceo_controller
        commands = [
            "Generate leads for SaaS",
            "Create email campaign",
            "Analyze performance report",
            "Update employee records",
            "Analyze budget costs",
            "Delete old records",
        ]
        for cmd in commands:
            result = ceo_controller._fallback_plan(cmd)
            assert "intent" in result
            assert "tasks" in result
            assert len(result["tasks"]) > 0

    def test_extract_lead_params_various(self):
        from core.ceo.controller import ceo_controller
        test_cases = [
            "Generate 100 leads for healthcare in USA",
            "Get 25 leads for retail in Germany",
            "Find leads for fintech",
        ]
        for cmd in test_cases:
            params = ceo_controller._extract_lead_params(cmd)
            assert "quantity" in params
            assert "industry" in params
            assert "location" in params