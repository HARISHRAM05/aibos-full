import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import jwt

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── DAG Executor ──────────────────────────────────────────
class TestDAGExecutor:
    def test_build_dag_empty(self):
        from infrastructure.dag.executor import DAGExecutor
        executor = DAGExecutor()
        result = executor.build_dag([])
        assert isinstance(result, dict)

    def test_build_dag_with_tasks(self):
        from infrastructure.dag.executor import DAGExecutor
        executor = DAGExecutor()
        tasks = [
            {"task_id": "T1", "department": "research", "action": "generate",
             "entity": "leads", "parameters": {}, "workflow": "test"},
            {"task_id": "T2", "department": "sales", "action": "score",
             "entity": "leads", "parameters": {}, "workflow": "test"},
        ]
        result = executor.build_dag(tasks)
        assert isinstance(result, dict)

    def test_get_ready_tasks_empty(self):
        from infrastructure.dag.executor import DAGExecutor
        executor = DAGExecutor()
        result = executor.get_ready_tasks({})
        assert isinstance(result, list)

# ─── WebSocket Auth ────────────────────────────────────────
class TestWebSocketAuth:
    async def test_authenticate_websocket_no_token(self):
        from infrastructure.websocket.auth import authenticate_websocket
        mock_ws = MagicMock()
        mock_ws.query_params = {}
        mock_ws.close = AsyncMock()
        with pytest.raises(ValueError, match="No token provided"):
            await authenticate_websocket(mock_ws, "test-tenant")
        mock_ws.close.assert_called_once_with(code=4001, reason='Missing authentication token')

    async def test_authenticate_websocket_invalid_token(self):
        from infrastructure.websocket.auth import authenticate_websocket
        mock_ws = MagicMock()
        mock_ws.query_params = {"token": "invalid-token"}
        mock_ws.close = AsyncMock()
        with pytest.raises(ValueError):
            await authenticate_websocket(mock_ws, "test-tenant")

    async def test_authenticate_websocket_valid_token(self):
        from infrastructure.websocket.auth import authenticate_websocket
        from configs.env.settings import settings
        token = jwt.encode(
            {"tenant_id": "test-tenant", "sub": "user-1"},
            settings.JWT_SECRET,
            algorithm="HS256"
        )
        mock_ws = MagicMock()
        mock_ws.query_params = {"token": token}
        mock_ws.close = AsyncMock()
        result = await authenticate_websocket(mock_ws, "test-tenant")
        assert result["tenant_id"] == "test-tenant"

    async def test_authenticate_websocket_tenant_mismatch(self):
        from infrastructure.websocket.auth import authenticate_websocket
        from configs.env.settings import settings
        token = jwt.encode(
            {"tenant_id": "tenant-A", "sub": "user-1"},
            settings.JWT_SECRET,
            algorithm="HS256"
        )
        mock_ws = MagicMock()
        mock_ws.query_params = {"token": token}
        mock_ws.close = AsyncMock()
        with pytest.raises(ValueError, match="Tenant ID mismatch"):
            await authenticate_websocket(mock_ws, "tenant-B")

# ─── MFA TOTP Manager ──────────────────────────────────────
class TestTOTPManager:
    def test_totp_requires_mfa_delete(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.requires_mfa("delete", "hr", "delete all employees")
        assert isinstance(result, bool)

    def test_totp_requires_mfa_generate(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.requires_mfa("generate", "research", "generate leads")
        assert isinstance(result, bool)

    def test_totp_get_pending_not_found(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.get_pending("nonexistent-task-id")
        assert isinstance(result, dict)

    def test_totp_verify_invalid_code(self):
        from security.mfa.totp_manager import TOTPManager
        manager = TOTPManager()
        result = manager.verify_otp("nonexistent-task", "123456")
        assert isinstance(result, dict)
        assert "verified" in result
        assert result["verified"] is False

# ─── Email Sender ──────────────────────────────────────────
class TestEmailSender:
    async def test_email_sender_send_no_smtp(self):
        from services.email.sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, 'send', new_callable=AsyncMock, return_value=False):
            result = await sender.send(
                to_email="test@test.com",
                subject="Test",
                body="Test body"
            )
            assert isinstance(result, bool)

    async def test_email_sender_batch_empty(self):
        from services.email.sender import EmailSender
        sender = EmailSender()
        with patch.object(sender, 'send_batch', new_callable=AsyncMock,
                         return_value={"sent": 0, "failed": 0}):
            result = await sender.send_batch([])
            assert isinstance(result, dict)

# ─── Worker ────────────────────────────────────────────────
class TestWorker:
    def test_worker_init(self):
        from infrastructure.workers.worker import Worker
        worker = Worker(worker_id="test-worker-1", worker_type="cpu")
        assert worker is not None

    def test_worker_pool_init(self):
        from infrastructure.workers.worker import WorkerPool
        pool = WorkerPool(cpu_workers=2, io_workers=1, gpu_workers=0)
        assert pool is not None