"""FastAPI web server with WebSocket for real-time UI updates."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from trackviewer.models import NowPlayingState

logger = logging.getLogger(__name__)

app = FastAPI(title="TrackViewer")

# Serve static files (album art cache, etc.)
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class ConnectionManager:
    """Manages WebSocket connections and broadcasts state updates."""

    def __init__(self):
        self._connections: list[WebSocket] = []
        self._current_state: NowPlayingState = NowPlayingState()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)
        # Send current state immediately
        await ws.send_text(self._current_state.model_dump_json())

    def disconnect(self, ws: WebSocket):
        if ws in self._connections:
            self._connections.remove(ws)

    async def broadcast(self, state: NowPlayingState):
        """Push state to all connected clients."""
        self._current_state = state
        payload = state.model_dump_json()
        dead = []
        for ws in self._connections:
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    @property
    def current_state(self) -> NowPlayingState:
        return self._current_state


manager = ConnectionManager()


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the main UI page."""
    html_path = STATIC_DIR / "index.html"
    if html_path.exists():
        return HTMLResponse(html_path.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>TrackViewer</h1><p>Static files not found.</p>")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            # Keep connection alive; client can send pings
            data = await ws.receive_text()
            # Could handle client commands here in the future
    except WebSocketDisconnect:
        manager.disconnect(ws)
