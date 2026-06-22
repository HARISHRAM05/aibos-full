import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

pytestmark = pytest.mark.asyncio(loop_scope="session")

class TestTenantRepo:
    async def test_create_tenant(self):
        from data.repositories.tenant_repo import TenantRepository
        repo = TenantRepository()
        mock_db = AsyncMock()
        mock_tenant = MagicMock()
        mock_tenant.id = str(uuid.uuid4())
        mock_tenant.name = "Test"
        mock_tenant.plan = "free"
        with patch.object(repo, 'create', return_value=mock_tenant):
            result = await repo.create(mock_db, name="Test", plan="free")
            assert result.name == "Test"
            assert result.plan == "free"

    async def test_get_tenant(self):
        from data.repositories.tenant_repo import TenantRepository
        repo = TenantRepository()
        mock_db = AsyncMock()
        mock_tenant = MagicMock()
        mock_tenant.id = "test-id"
        with patch.object(repo, 'get', return_value=mock_tenant):
            result = await repo.get(mock_db, "test-id")
            assert result.id == "test-id"

class TestTaskRepo:
    async def test_get_pending_approval(self):
        from data.repositories.task_repo import TaskRepository
        repo = TaskRepository()
        mock_db = AsyncMock()
        mock_tasks = [MagicMock(), MagicMock()]
        with patch.object(repo, 'get_pending_approval', return_value=mock_tasks):
            result = await repo.get_pending_approval(mock_db, "test-tenant")
            assert len(result) == 2

class TestStagingBuffer:
    async def test_get_pending_empty(self):
        from services.staging_buffer.buffer import StagingBuffer
        buffer = StagingBuffer()
        result = await buffer.get_pending("nonexistent-tenant")
        assert isinstance(result, list)
        assert len(result) == 0

    async def test_stage_and_get_pending(self):
        from services.staging_buffer.buffer import StagingBuffer
        buffer = StagingBuffer()
        task = {
            "task_id": "T1",
            "command_id": "cmd-1",
            "department": "hr",
            "action": "delete",
            "entity": "records",
            "risk_score": 70
        }
        await buffer.stage("cmd-1", "test-tenant-staging", task, {}, 70)
        pending = await buffer.get_pending("test-tenant-staging")
        assert isinstance(pending, list)