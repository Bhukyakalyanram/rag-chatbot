import uuid

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    department: str | None = None
    role: str = Field(default="customer", description="admin | manager | staff | customer")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class RoleOut(BaseModel):
    id: uuid.UUID
    name: str

    class Config:
        from_attributes = True


class UserOut(BaseModel):
    id: uuid.UUID
    name: str
    email: EmailStr
    department: str | None
    is_active: bool
    role: RoleOut

    class Config:
        from_attributes = True
