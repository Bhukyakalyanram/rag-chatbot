from pydantic import BaseModel


class UserUpdate(BaseModel):
    role: str | None = None          # admin | manager | staff | customer
    is_active: bool | None = None
    department: str | None = None
