"""Clients and client users (admin only). Owned by Adam (F2).

Placeholder from the skeleton: the router is already registered in app/main.py.
Add the endpoints below exactly as written in docs/CONTRACT.md section 5.3.

Endpoints:
- GET    /clients
- POST   /clients
- GET    /clients/{client_id}
- PATCH  /clients/{client_id}
- GET    /clients/{client_id}/users
- POST   /clients/{client_id}/users
Every endpoint depends on AdminUser (app.api.deps).
"""

from fastapi import APIRouter

router = APIRouter(tags=["clients"])
