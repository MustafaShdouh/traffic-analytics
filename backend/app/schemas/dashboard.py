"""Dashboard response models. Owned by Ali.

Matches docs/CONTRACT.md section 5.5. We start with DashboardSite in PR #1
and add the remaining models in PR #2 and PR #3.
"""

from datetime import date

from pydantic import BaseModel

from app.models import BusinessType, SiteStatus


class DashboardSite(BaseModel):
    id: int
    name: str
    client_name: str
    business_type: BusinessType
    status: SiteStatus
    data_from: date | None
    data_to: date | None
    days_of_data: int
