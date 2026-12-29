from datetime import date
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.models.payment import Payment
from app.schemas.overview import OverviewSummary
from app.services.overview_service import _local_calendar_date, six_month_starts


def test_six_month_starts_include_current_month_and_cross_year_boundary() -> None:
    starts = six_month_starts(date(2027, 2, 12))
    assert starts == [
        date(2026, 9, 1),
        date(2026, 10, 1),
        date(2026, 11, 1),
        date(2026, 12, 1),
        date(2027, 1, 1),
        date(2027, 2, 1),
    ]


def test_six_month_starts_for_january() -> None:
    assert six_month_starts(date(2027, 1, 1))[0] == date(2026, 8, 1)


def test_local_calendar_date_uses_literal_gym_timezone() -> None:
    local_day = _local_calendar_date(Payment.paid_at)
    statement = select(local_day.label("local_day")).where(local_day >= date(2026, 12, 1)).group_by(local_day)
    compiled = str(statement.compile(dialect=postgresql.dialect()))
    assert "timezone('Asia/Kolkata'" in compiled
    assert "Asia/Kolkata" not in statement.compile(dialect=postgresql.dialect()).params.values()


def test_overview_response_schema_accepts_live_database_payload() -> None:
    member_id = uuid4()
    membership_id = uuid4()
    response = OverviewSummary.model_validate({
        "as_of_date": "2026-12-29",
        "total_members": 3,
        "active_memberships": 2,
        "monthly_collections_paise": 250000,
        "expiring_in_7_days": 1,
        "membership_health": {"active": 2, "pending_payment": 1, "other": 0, "total": 3},
        "revenue_buckets": [
            {"label": "Dec", "month_start": "2026-12-01", "revenue_paise": 250000}
        ],
        "upcoming_expiries": [{
            "id": str(membership_id), "member_id": str(member_id), "member_name": "Test Member",
            "plan_name": "Monthly", "end_date": "2026-12-31", "days_remaining": 2,
        }],
        "recent_members": [{
            "id": str(member_id), "full_name": "Test Member", "goals": ["fitness"],
            "created_at": "2026-12-28T10:00:00+05:30",
        }],
    })
    assert response.total_members == 3
    assert response.monthly_collections_paise == 250000
    assert response.upcoming_expiries[0].days_remaining == 2
