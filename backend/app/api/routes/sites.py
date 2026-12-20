"""Sites, publishing (admin only). Owned by Adam (F2, F6).

Placeholder from the skeleton: the router is already registered in app/main.py.
Add the endpoints below exactly as written in docs/CONTRACT.md sections 5.3 and 5.4.

Endpoints:
- GET    /clients/{client_id}/sites
- POST   /clients/{client_id}/sites
- GET    /sites/{site_id}
- PATCH  /sites/{site_id}
- POST   /sites/{site_id}/publish     (409 if no processed video)
- POST   /sites/{site_id}/unpublish
Every endpoint depends on AdminUser and loads the site with get_site_for_admin.
"""

from fastapi import APIRouter

router = APIRouter(tags=["sites"])
