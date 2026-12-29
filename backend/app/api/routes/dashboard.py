"""Client dashboard data. Owned by Ali (F7).

Endpoints match docs/CONTRACT.md section 5.5.
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import CurrentUser, SessionDep, get_site_for_viewer
from app.models import ObjectClass
from app.schemas.dashboard import Bucket, DashboardSite, Summary, TimeSeries
from app.services.stats import (
    DateRangeError,
    get_site_summary,
    get_site_timeseries,
    list_dashboard_sites,
)

router = APIRouter(tags=["dashboard"])


def _parse_classes(raw: str | None) -> frozenset[ObjectClass] | None:
    """Parse a comma-separated ?classes= query param into ObjectClass values."""
    if not raw or not raw.strip():
        return None
    parsed: set[ObjectClass] = set()
    for part in raw.split(","):
        value = part.strip().lower()
        if not value:
            continue
        try:
            parsed.add(ObjectClass(value))
        except ValueError as exc:
            valid = ", ".join(c.value for c in ObjectClass)
            raise HTTPException(
                status_code=422,
                detail=f"Unknown object class '{value}'. Valid values: {valid}.",
            ) from exc
    return frozenset(parsed) or None


@router.get("/dashboard/sites", response_model=list[DashboardSite])
def list_sites(session: SessionDep, user: CurrentUser) -> list[DashboardSite]:
    """FR-24: list own published sites for a client, or all sites for an admin."""
    return list_dashboard_sites(session, user)


@router.get("/dashboard/sites/{site_id}/summary", response_model=Summary)
def get_summary(
    site_id: int,
    session: SessionDep,
    user: CurrentUser,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
) -> Summary:
    get_site_for_viewer(site_id, session, user)
    try:
        return get_site_summary(session, site_id, date_from=date_from, date_to=date_to)
    except DateRangeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/dashboard/sites/{site_id}/timeseries", response_model=TimeSeries)
def get_timeseries(
    site_id: int,
    session: SessionDep,
    user: CurrentUser,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
    bucket: Bucket = "hour",
    classes: str | None = None,
) -> TimeSeries:
    get_site_for_viewer(site_id, session, user)
    selected_classes = _parse_classes(classes)
    try:
        return get_site_timeseries(
            session,
            site_id,
            date_from=date_from,
            date_to=date_to,
            bucket=bucket,
            classes=selected_classes,
        )
    except DateRangeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
