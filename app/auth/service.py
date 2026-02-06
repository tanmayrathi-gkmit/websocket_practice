from uuid import UUID

from fastapi import HTTPException, status
from jose import JWTError, jwt

from app.auth import crud
from app.auth.jwt_handler import ALGO, SECRET, create_access_token, create_refresh_token
from app.auth.schemas import TokenResponse
from app.auth.utils import hash_password, verify_password


async def register_user_service(db, email: str, password: str):
    if await crud.get_user_by_email(db, email):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Email already registered")

    user = await crud.create_user(db, email, hash_password(password))
    return {"message": "User registered successfully", "user_id": str(user.id)}


async def login_user(db, email: str, password: str):
    user = await crud.get_user_by_email(db, email)
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")

    return TokenResponse(
        access=create_access_token(user),
        refresh=create_refresh_token(user),
    )


async def refresh_tokens(db, refresh_token: str):
    try:
        payload = jwt.decode(refresh_token, SECRET, algorithms=[ALGO])
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    if payload.get("type") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token type")

    jti = payload["jti"]
    uid = payload["sub"]

    if await crud.is_refresh_blacklisted(db, jti):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token already used")

    user = await crud.get_user_by_id(db, UUID(uid))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")

    if payload["token_version"] != user.token_version:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token invalidated")

    await crud.blacklist_refresh_token(db, user.id, jti, payload["exp"])

    return TokenResponse(
        access=create_access_token(user),
        refresh=create_refresh_token(user),
    )


async def change_password_service(db, user, old: str, new: str):
    if not verify_password(old, user.hashed_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Incorrect old password")

    await crud.update_user_password(db, user, hash_password(new))
    return {"message": "Password updated & all sessions invalidated"}


async def logout_user_service(db, refresh_token: str):
    try:
        payload = jwt.decode(refresh_token, SECRET, algorithms=[ALGO])
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

    if payload.get("type") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token type")

    jti = payload["jti"]
    uid = payload["sub"]

    # Already blacklisted = already logged out
    if await crud.is_refresh_blacklisted(db, jti):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token already invalidated")

    # Blacklist this refresh token (single device logout)
    await crud.blacklist_refresh_token(db, UUID(uid), jti, payload["exp"])

    return {"message": "Logged out successfully"}


async def logout_all_service(db, user):
    # Increment version → invalidates ALL tokens everywhere
    user.token_version += 1
    await db.commit()
    return {"message": "Logged out from all devices"}
