import asyncio
import json
import logging
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.app.database import get_redis

logger = logging.getLogger("kisanq.ws")

router = APIRouter(tags=["WebSocket"])

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, room: str, websocket: WebSocket):
        await websocket.accept()
        if room not in self.active_connections:
            self.active_connections[room] = set()
        self.active_connections[room].add(websocket)
        logger.info("WebSocket connected to room: %s (total: %d)", room, len(self.active_connections[room]))

    def disconnect(self, room: str, websocket: WebSocket):
        if room in self.active_connections:
            self.active_connections[room].discard(websocket)
            if not self.active_connections[room]:
                del self.active_connections[room]
        logger.info("WebSocket disconnected from room: %s", room)

    async def broadcast(self, room: str, message: dict):
        if room in self.active_connections:
            dead_sockets = set()
            for ws in self.active_connections[room]:
                try:
                    await ws.send_text(json.dumps(message))
                except Exception:
                    dead_sockets.add(ws)
            for ws in dead_sockets:
                self.active_connections[room].discard(ws)

manager = ConnectionManager()

@router.websocket("/ws/queue/{centre_id}")
async def queue_websocket(websocket: WebSocket, centre_id: int):
    room = f"centre_{centre_id}"
    await manager.connect(room, websocket)
    try:
        while True:
            # Keep-alive heartbeat ping/pong
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        manager.disconnect(room, websocket)
    except Exception:
        manager.disconnect(room, websocket)

@router.websocket("/ws/simulator")
async def simulator_websocket(websocket: WebSocket):
    room = "simulator"
    await manager.connect(room, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        manager.disconnect(room, websocket)
    except Exception:
        manager.disconnect(room, websocket)
