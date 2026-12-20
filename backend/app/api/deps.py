"""Shared FastAPI dependencies. Owned by Zaid (F1). Contract section 6.1.

Every route must use these instead of writing its own auth or ownership checks.
"""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.security import decode_token
from app.models import Role, Site, SiteStatus, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/login/access-token")

SessionDep = Annotated[Session, Depends(get_db)]
TokenDep = Annotated[str, Depends(oauth2_scheme)]


def get_current_user(session: SessionDep, token: TokenDep) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise credentials_error from None
    user = session.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_admin(user: CurrentUser) -> User:
    if user.role != Role.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return user


AdminUser = Annotated[User, Depends(get_current_admin)]


def get_site_for_viewer(site_id: int, session: Session, user: User) -> Site:
    """404 if missing. Admin: any site. Client: own client AND published, else 403 (NFR-2)."""
    site = session.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")
    if user.role == Role.admin:
        return site
    if site.client_id != user.client_id or site.status != SiteStatus.published:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your site")
    return site


def get_site_for_admin(site_id: int, session: Session) -> Site:
    """404 if missing. Call only from routes that already depend on AdminUser."""
    site = session.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")
    return site
