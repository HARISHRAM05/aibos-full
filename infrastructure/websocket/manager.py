"""WebSocket Manager — broadcasts real-time updates to connected clients."""
import json
from typing import Dict, Set
from fastapi import WebSocket
from observability.logging.logger import get_logger

logger = get_logger(__name__)

class WebSocketManager:
    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, tenant_id: str):
        """Connect — only call this if websocket is NOT already accepted."""
        await websocket.accept()
        self._register(websocket, tenant_id)
        logger.info(f"WebSocket connected: tenant={tenant_id}")

    def register(self, websocket: WebSocket, tenant_id: str):
        """Register an already-accepted websocket (GAP 2 — used after JWT auth)."""
        self._register(websocket, tenant_id)
        logger.info(f"WebSocket registered: tenant={tenant_id}")

    def _register(self, websocket: WebSocket, tenant_id: str):
        if tenant_id not in self.connections:
            self.connections[tenant_id] = set()
        self.connections[tenant_id].add(websocket)

    def disconnect(self, websocket: WebSocket, tenant_id: str):
        if tenant_id in self.connections:
            self.connections[tenant_id].discard(websocket)
            logger.info(f"WebSocket disconnected: tenant={tenant_id}")

    async def broadcast(self, tenant_id: str, event: str, data: dict):
        if tenant_id not in self.connections:
            return
        message = json.dumps({"event": event, "data": data})
        dead = set()
        for ws in self.connections[tenant_id]:
            try:
                await ws.send_text(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.connections[tenant_id].discard(ws)

ws_manager = WebSocketManager()