"""Login and current user. Owned by Zaid (F1). Contract section 5.2.

Working first version from the skeleton. Zaid's tasks here:
- account lock after LOGIN_MAX_FAILURES failures for LOGIN_LOCK_MINUTES (NFR-3, HTTP 423)
- reset failed_login_count on success
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep
from app.core.security import create_access_token, verify_password
from app.models import User
from app.schemas.auth import Token, UserPublic

router = APIRouter(tags=["auth"])


@router.post("/login/access-token", response_model=Token)
def login_access_token(
    session: SessionDep, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
) -> Token:
    email = form_data.username.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return Token(access_token=create_access_token(user.id))


@router.get("/users/me", response_model=UserPublic)
def read_me(current_user: CurrentUser) -> User:
    return current_user
