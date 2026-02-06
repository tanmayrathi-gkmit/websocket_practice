from typing import Dict, List
from fastapi import WebSocket


class ChatConnectionManager:
    def __init__(self):
        self.active_users: Dict[str, WebSocket] = {}  # user_id → socket

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_users[user_id] = websocket

    def disconnect(self, user_id: str):
        self.active_users.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: str):
        websocket = self.active_users.get(user_id)
        if websocket:
            await websocket.send_text(message)


manager = ChatConnectionManager()
