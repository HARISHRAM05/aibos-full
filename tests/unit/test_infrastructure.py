import pytest
from unittest.mock import AsyncMock, MagicMock

pytestmark = pytest.mark.asyncio(loop_scope="session")

# ─── AB Testing Framework ──────────────────────────────────
class TestABFramework:
    def test_ab_framework_get_stats(self):
        from infrastructure.ab_testing.framework import ab_framework
        stats = ab_framework.get_stats()
        assert isinstance(stats, dict)

    def test_ab_framework_get_recommendation(self):
        from infrastructure.ab_testing.framework import ab_framework
        rec = ab_framework.get_recommendation()
        assert isinstance(rec, str)

    def test_ab_framework_assign_variant(self):
        from infrastructure.ab_testing.framework import ab_framework
        variant = ab_framework.assign_variant("test-request-id")
        assert isinstance(variant, str)

    def test_ab_framework_get_model_for_variant(self):
        from infrastructure.ab_testing.framework import ab_framework
        variant = ab_framework.assign_variant("test-id-2")
        model = ab_framework.get_model_for_variant(variant)
        assert isinstance(model, dict)

    def test_ab_framework_record_result(self):
        from infrastructure.ab_testing.framework import ab_framework
        variant = ab_framework.assign_variant("test-id-3")
        # Should not raise
        ab_framework.record_result(variant, "test-id-3", 100, True, 0.001)

# ─── WebSocket Manager ─────────────────────────────────────
class TestWebSocketManager:
    def test_ws_manager_init(self):
        from infrastructure.websocket.manager import WebSocketManager
        manager = WebSocketManager()
        assert hasattr(manager, 'connections')
        assert isinstance(manager.connections, dict)

    def test_ws_manager_disconnect_nonexistent(self):
        from infrastructure.websocket.manager import WebSocketManager
        manager = WebSocketManager()
        mock_ws = MagicMock()
        manager.disconnect(mock_ws, "nonexistent-tenant")

    def test_ws_manager_register(self):
        from infrastructure.websocket.manager import WebSocketManager
        manager = WebSocketManager()
        mock_ws = MagicMock()
        manager.register(mock_ws, "test-tenant-ws")
        assert "test-tenant-ws" in manager.connections
        assert mock_ws in manager.connections["test-tenant-ws"]

    def test_ws_manager_disconnect_after_register(self):
        from infrastructure.websocket.manager import WebSocketManager
        manager = WebSocketManager()
        mock_ws = MagicMock()
        manager.register(mock_ws, "test-tenant-ws2")
        manager.disconnect(mock_ws, "test-tenant-ws2")
        assert mock_ws not in manager.connections.get("test-tenant-ws2", set())

    async def test_ws_manager_broadcast_no_connections(self):
        from infrastructure.websocket.manager import WebSocketManager
        manager = WebSocketManager()
        await manager.broadcast("nonexistent", "test_event", {"data": "test"})

# ─── Error Recovery ────────────────────────────────────────
class TestErrorRecovery:
    async def test_handle_task_failure_not_found(self):
        from infrastructure.workers.error_recovery import ErrorRecovery
        recovery = ErrorRecovery()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await recovery.handle_task_failure("nonexistent-id", "test error", mock_db)
        assert "action" in result

    async def test_rollback_command_no_tasks(self):
        from infrastructure.workers.error_recovery import ErrorRecovery
        recovery = ErrorRecovery()
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute = AsyncMock(return_value=mock_result)
        result = await recovery.rollback_command("cmd-123", "tenant-123", mock_db)
        assert "rolled_back" in result

# ─── Entity Resolver ───────────────────────────────────────
class TestEntityResolver:
    async def test_resolve_non_destructive_action(self):
        from core.entity_resolver.resolver import EntityResolver
        resolver = EntityResolver()
        task = {
            "action": "generate",
            "entity": "leads",
            "department": "research",
            "parameters": {}
        }
        mock_db = AsyncMock()
        result = await resolver.resolve(task, "test-tenant", mock_db)
        assert result["resolved"] is True
        assert result["clarification_needed"] is False

    async def test_resolve_hr_delete_with_name(self):
        from core.entity_resolver.resolver import EntityResolver
        resolver = EntityResolver()
        task = {
            "action": "delete",
            "entity": "employee",
            "department": "hr",
            "parameters": {"employee_name": "Mr. Sohan"}
        }
        mock_db = AsyncMock()
        result = await resolver.resolve(task, "test-tenant", mock_db)
        assert result["resolved"] is True

    def test_extract_name_from_command(self):
        from core.entity_resolver.resolver import EntityResolver
        resolver = EntityResolver()
        name = resolver._extract_name_from_command("Delete Mr. Sohan from records")
        assert isinstance(name, str)

# ─── Intent Classifier ─────────────────────────────────────
class TestIntentClassifier:
    def test_classifier_classify_lead_command(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.classify("Generate 50 leads for SaaS companies")
        assert isinstance(result, dict)
        assert "intent" in result

    def test_classifier_classify_campaign_command(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.classify("Create Facebook campaign for clothing brand")
        assert isinstance(result, dict)
        assert "intent" in result

    def test_classifier_should_use_llm(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        result = classifier.should_use_llm("Generate leads")
        assert isinstance(result, bool)

    def test_classifier_get_stats(self):
        from services.router.intent_classifier import IntentClassifier
        classifier = IntentClassifier()
        stats = classifier.get_stats()
        assert isinstance(stats, dict)

# ─── Vault Secrets ─────────────────────────────────────────
class TestVaultSecrets:
    def test_get_secret_in_development(self):
        from core.secrets.vault import get_secret
        import os
        os.environ['ENVIRONMENT'] = 'development'
        os.environ['TEST_SECRET_KEY'] = 'test_value'
        result = get_secret('aibos/test', 'TEST_SECRET_KEY')
        assert result == 'test_value'

    def test_get_vault_client_dev_mode(self):
        from core.secrets.vault import get_vault_client
        # In dev mode vault client may be None — that's ok
        client = get_vault_client()
        assert client is None or hasattr(client, 'is_authenticated')