"""Client dashboard data. Owned by Ali (F7).

Endpoints match docs/CONTRACT.md section 5.5.
"""

from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.schemas.dashboard import DashboardSite
from app.services.stats import list_dashboard_sites

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/sites", response_model=list[DashboardSite])
def list_sites(session: SessionDep, user: CurrentUser) -> list[DashboardSite]:
    """FR-24: list own published sites for a client, or all sites for an admin."""
    return list_dashboard_sites(session, user)
