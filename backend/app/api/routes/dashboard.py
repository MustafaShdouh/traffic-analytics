"""Client dashboard data. Owned by Ali (F7).

Placeholder from the skeleton: the router is already registered in app/main.py.
Add the endpoints below exactly as written in docs/CONTRACT.md section 5.5.

Endpoints:
- GET /dashboard/sites
- GET /dashboard/sites/{site_id}/summary
- GET /dashboard/sites/{site_id}/timeseries
- GET /dashboard/sites/{site_id}/heatmap
- GET /dashboard/sites/{site_id}/directions
- GET /dashboard/sites/{site_id}/stops
Always load the site with get_site_for_viewer (client: own + published only, else 403).
Put the queries in app/services/stats.py.
"""

from fastapi import APIRouter

router = APIRouter(tags=["dashboard"])
