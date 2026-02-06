import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import get_current_user
from sqlalchemy import text
from app.chat.manager import manager
from app.settings import settings
from app.models import ChatMessage
from app.database import get_db
from sqlalchemy import select, or_
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.websocket("/ws")
async def chat_ws(
    websocket: WebSocket,
    db: AsyncSession = Depends(get_db),
):
    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=4001)
        return

    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        user_id = payload["sub"]
    except JWTError:
        await websocket.close(code=4002)
        return

    # Connect user
    await manager.connect(user_id, websocket)

    try:
        while True:
            text = await websocket.receive_text()
            data = json.loads(text)

            receiver = data["receiver_id"]
            message = data["message"]

            # Store in DB
            msg = ChatMessage(sender_id=user_id, receiver_id=receiver, message=message)
            db.add(msg)
            await db.commit()

            # Send to receiver (if online)
            await manager.send_to_user(receiver, f"{user_id}: {message}")

            # Also send echo to sender
            await websocket.send_text(f"You: {message}")

    except WebSocketDisconnect:
        manager.disconnect(user_id)


@router.get("/messages/{user_id}")
async def get_messages(
    user_id: str,
    me=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    q = await db.execute(
        select(ChatMessage)
        .where(
            or_(
                (ChatMessage.sender_id == str(me.id)) & (ChatMessage.receiver_id == user_id),
                (ChatMessage.sender_id == user_id) & (ChatMessage.receiver_id == str(me.id)),
            )
        )
        .order_by(ChatMessage.created_at)
    )

    messages = q.scalars().all()
    return messages