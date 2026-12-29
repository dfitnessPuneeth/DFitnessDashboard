from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel


class OverviewRevenueBucket(BaseModel):
    label: str
    month_start: date
    revenue_paise: int


class OverviewMembershipHealth(BaseModel):
    active: int
    pending_payment: int
    other: int
    total: int


class OverviewExpiringMembership(BaseModel):
    id: UUID
    member_id: UUID
    member_name: str
    plan_name: str
    end_date: date
    days_remaining: int


class OverviewRecentMember(BaseModel):
    id: UUID
    full_name: str
    goals: list[str]
    created_at: datetime


class OverviewSummary(BaseModel):
    as_of_date: date
    total_members: int
    active_memberships: int
    monthly_collections_paise: int
    expiring_in_7_days: int
    membership_health: OverviewMembershipHealth
    revenue_buckets: list[OverviewRevenueBucket]
    upcoming_expiries: list[OverviewExpiringMembership]
    recent_members: list[OverviewRecentMember]
