import json
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active: dict[str, list[WebSocket]] = {}

    async def connect(self, project_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active.setdefault(project_id, []).append(websocket)

    def disconnect(self, project_id: str, websocket: WebSocket):
        conns = self.active.get(project_id, [])
        if websocket in conns:
            conns.remove(websocket)

    async def broadcast(self, project_id: str, message: dict):
        for ws in list(self.active.get(project_id, [])):
            try:
                await ws.send_text(json.dumps(message))
            except Exception:
                self.disconnect(project_id, ws)


manager = ConnectionManager()
