from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession
from app.admin.websockets.chat_manager import ConnectionManager
from app.common.db import get_session

router = APIRouter()
manager = ConnectionManager()


# chat
@router.websocket("/ws/chat/{user_id:int}/{req_id:int}")
async def chat_ws(
    websocket: WebSocket,
    user_id: int = Path(..., ge=1),
    req_id: int = Path(..., ge=0),
    session: AsyncSession = Depends(get_session),
):
    conv_key = f"{user_id}:{req_id}"
    await manager.connect(websocket, conv_key)

    try:
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        manager.disconnect(websocket, conv_key)


# chats
@router.websocket("/ws/messages")
async def messages_ws(
    websocket: WebSocket,
    session: AsyncSession = Depends(get_session),
):
    key = "messages"
    await manager.connect(websocket, key)
    try:
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        manager.disconnect(websocket, key)