from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt_handler import ALGO, SECRET
from app.auth.models import User
from app.database import get_db


async def get_current_user(
    authorization: str | None = Header(default=None), db: AsyncSession = Depends(get_db)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid token")

    token = authorization.split()[1]

    try:
        payload = jwt.decode(
            token, SECRET, algorithms=[ALGO], options={"verify_exp": True}
        )
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    if payload.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Access token required")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token payload")

    user = await db.get(User, UUID(user_id))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")

    if payload["token_version"] != user.token_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token invalidated")

    return user
