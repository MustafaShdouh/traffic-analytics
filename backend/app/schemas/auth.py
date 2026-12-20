"""Auth request/response models. Owned by Zaid. Contract section 5.2."""

from sqlmodel import SQLModel

from app.models import Role


class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


class UserPublic(SQLModel):
    id: int
    email: str
    full_name: str | None
    role: Role
    client_id: int | None
    is_active: bool
