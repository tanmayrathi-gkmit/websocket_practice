from fastapi import APIRouter, Depends

from app.auth.deps import get_current_user
from app.auth.schemas import (
    ChangePasswordSchema,
    LoginSchema,
    RefreshSchema,
    RegisterSchema,
    TokenResponse,
)
from app.auth.service import (
    change_password_service,
    login_user,
    logout_all_service,
    logout_user_service,
    refresh_tokens,
    register_user_service,
)
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register")
async def register(data: RegisterSchema, db=Depends(get_db)):
    return await register_user_service(db, data.email, data.password)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginSchema, db=Depends(get_db)):
    return await login_user(db, data.email, data.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshSchema, db=Depends(get_db)):
    return await refresh_tokens(db, data.refresh)


@router.post("/change-password")
async def change_password(
    data: ChangePasswordSchema,
    user=Depends(get_current_user),
    db=Depends(get_db),
):
    return await change_password_service(db, user, data.old_password, data.new_password)


@router.post("/logout")
async def logout(data: RefreshSchema, db=Depends(get_db)):
    return await logout_user_service(db, data.refresh)


@router.post("/logout-all")
async def logout_all(user=Depends(get_current_user), db=Depends(get_db)):
    return await logout_all_service(db, user)
