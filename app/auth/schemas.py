from pydantic import BaseModel, EmailStr, Field, validator


class RegisterSchema(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)

    @validator("password")
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long.")
        return v


class LoginSchema(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access: str
    refresh: str


class RefreshSchema(BaseModel):
    refresh: str


class ChangePasswordSchema(BaseModel):
    old_password: str
    new_password: str
