"""Live webcam preview (admin only). Owned by Mustafa (F9).

Placeholder from the skeleton: the router is already registered in app/main.py.
Add the endpoints below exactly as written in docs/CONTRACT.md section 5.6.

Endpoints:
- GET /preview/token
- GET /preview/stream?token=...&camera=0
"""

from fastapi import APIRouter

router = APIRouter(tags=["preview"])
