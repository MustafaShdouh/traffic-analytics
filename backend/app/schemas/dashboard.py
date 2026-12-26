"""Dashboard response models. Owned by Ali.

Matches docs/CONTRACT.md section 5.5. PR #1 added DashboardSite; PR #2 adds
Summary and TimeSeries (PR #3 will add Heatmap, Directions, and Stops).
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

from app.models import BusinessType, SiteStatus

Bucket = Literal["15min", "hour", "day"]


class DashboardSite(BaseModel):
    id: int
    name: str
    client_name: str
    business_type: BusinessType
    status: SiteStatus
    data_from: date | None
    data_to: date | None
    days_of_data: int


class PeakHour(BaseModel):
    weekday: int
    hour: int
    avg_count: float


class BusiestWeekday(BaseModel):
    weekday: int
    avg_count: float


class Summary(BaseModel):
    total_vehicles: int
    total_pedestrians: int
    reachable_share: float | None
    peak_hour: PeakHour | None
    busiest_weekday: BusiestWeekday | None
    vehicle_stops: int
    pedestrian_lingers: int
    days_of_data: int


class ClassCounts(BaseModel):
    person: int = 0
    bicycle: int = 0
    car: int = 0
    motorcycle: int = 0
    bus: int = 0
    truck: int = 0


class TimeSeriesPoint(BaseModel):
    start: datetime
    has_data: bool
    counts: ClassCounts | None


class TimeSeries(BaseModel):
    bucket: Bucket
    points: list[TimeSeriesPoint]
