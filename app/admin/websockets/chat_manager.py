from collections import defaultdict
from typing import List, Any, Dict, Set

from fastapi import WebSocket
from fastapi.encoders import jsonable_encoder


class ConnectionManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, ws: WebSocket, conv_key: str) -> None:
        await ws.accept()
        self.rooms[conv_key].add(ws)

    def disconnect(self, ws: WebSocket, conv_key: str) -> None:
        self.rooms[conv_key].discard(ws)

    async def broadcast(self, conv_key: str, message: str | dict) -> None:
        if isinstance(message, dict):
            import json
            message = json.dumps(message, default=str)

        dead: list[WebSocket] = []
        for ws in self.rooms.get(conv_key, []):
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, conv_key)
