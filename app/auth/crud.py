from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import BlacklistedToken, User


async def create_user(db: AsyncSession, email: str, hashed_pw: str):
    try:
        user = User(email=email, hashed_password=hashed_pw)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user
    except:
        await db.rollback()
        raise


async def get_user_by_email(db: AsyncSession, email: str):
    q = await db.execute(select(User).where(User.email == email))
    return q.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, uid: UUID):
    return await db.get(User, uid)


async def update_user_password(db: AsyncSession, user: User, hashed: str):
    try:
        user.hashed_password = hashed
        user.token_version += 1
        await db.commit()
        return user
    except:
        await db.rollback()
        raise


async def blacklist_refresh_token(db: AsyncSession, user_id: UUID, jti: str, exp: int):
    try:
        entry = BlacklistedToken(
            id=uuid4(),
            user_id=user_id,
            jti=jti,
            expires_at=datetime.utcfromtimestamp(exp),
        )
        db.add(entry)
        await db.commit()
        return entry
    except:
        await db.rollback()
        raise


async def is_refresh_blacklisted(db: AsyncSession, jti: str) -> bool:
    q = await db.execute(select(BlacklistedToken).where(BlacklistedToken.jti == jti))
    return q.scalar_one_or_none() is not None
