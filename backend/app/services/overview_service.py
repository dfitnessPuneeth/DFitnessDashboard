from calendar import month_abbr
from datetime import date, datetime, timedelta
from math import ceil
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, literal_column, select
from sqlalchemy.orm import Session

from app.models.catalog import Membership
from app.models.enums import MembershipStatus, PaymentStatus
from app.models.member import Member, MemberWorkoutGoal
from app.models.payment import Payment
from app.schemas.overview import OverviewSummary

GYM_TIMEZONE = ZoneInfo("Asia/Kolkata")


def gym_today() -> date:
    return datetime.now(GYM_TIMEZONE).date()


def six_month_starts(end_date: date) -> list[date]:
    """Return six calendar-month starts, including the month containing end_date."""
    month_index = end_date.year * 12 + end_date.month - 1 - 5
    starts: list[date] = []
    for offset in range(6):
        year, month_zero = divmod(month_index + offset, 12)
        starts.append(date(year, month_zero + 1, 1))
    return starts


def _local_calendar_date(column):
    # Use the same literal timezone expression in SELECT/WHERE/GROUP BY so
    # PostgreSQL sees identical expressions and uses the gym's calendar day.
    return cast(func.timezone(literal_column("'Asia/Kolkata'"), column), Date)


def get_overview(db: Session) -> OverviewSummary:
    today = gym_today()
    month_starts = six_month_starts(today)
    first_month = month_starts[0]

    total_members = int(
        db.scalar(
            select(func.count(Member.id)).where(Member.archived_at.is_(None))
        ) or 0
    )

    active_filter = (
        Membership.status == MembershipStatus.paid,
        Membership.start_date <= today,
        Membership.end_date >= today,
    )
    pending_filter = (Membership.status == MembershipStatus.pending_payment,)
    upcoming_filter = (Membership.status == MembershipStatus.paid, Membership.start_date > today)
    expired_filter = (Membership.status == MembershipStatus.paid, Membership.end_date < today)
    cancelled_filter = (Membership.status == MembershipStatus.cancelled,)
    expiring_filter = (
        Membership.status == MembershipStatus.paid,
        Membership.end_date.between(today, today + timedelta(days=7)),
    )

    def count_memberships(*criteria) -> int:
        return int(db.scalar(select(func.count(Membership.id)).where(*criteria)) or 0)

    active_count = count_memberships(*active_filter)
    pending_count = count_memberships(*pending_filter)
    upcoming_count = count_memberships(*upcoming_filter)
    expired_count = count_memberships(*expired_filter)
    cancelled_count = count_memberships(*cancelled_filter)
    expiring_count = count_memberships(*expiring_filter)
    membership_total = count_memberships()
    other_count = upcoming_count + expired_count + cancelled_count

    paid_day = _local_calendar_date(Payment.paid_at)
    successful_payment_filter = (
        Payment.status == PaymentStatus.succeeded,
        Payment.paid_at.is_not(None),
    )
    monthly_collections = int(
        db.scalar(
            select(func.coalesce(func.sum(Payment.amount_paise), 0)).where(
                *successful_payment_filter,
                paid_day.between(date(today.year, today.month, 1), today),
            )
        ) or 0
    )

    daily_revenue_rows = db.execute(
        select(paid_day.label("local_day"), func.coalesce(func.sum(Payment.amount_paise), 0))
        .where(*successful_payment_filter, paid_day.between(first_month, today))
        .group_by(paid_day)
        .order_by(paid_day)
    ).all()
    month_totals = {(start.year, start.month): 0 for start in month_starts}
    for local_day, amount_paise in daily_revenue_rows:
        key = (local_day.year, local_day.month)
        if key in month_totals:
            month_totals[key] += int(amount_paise or 0)

    revenue_buckets = [
        {
            "label": month_abbr[start.month],
            "month_start": start,
            "revenue_paise": month_totals[(start.year, start.month)],
        }
        for start in month_starts
    ]

    expiry_rows = db.execute(
        select(Membership, Member)
        .join(Member, Member.id == Membership.member_id)
        .where(*expiring_filter)
        .order_by(Membership.end_date.asc(), Member.full_name.asc())
        .limit(4)
    ).all()
    upcoming_expiries = [
        {
            "id": membership.id,
            "member_id": member.id,
            "member_name": member.full_name,
            "plan_name": membership.plan_name,
            "end_date": membership.end_date,
            "days_remaining": max(0, (membership.end_date - today).days),
        }
        for membership, member in expiry_rows
    ]

    recent_member_rows = db.scalars(
        select(Member)
        .where(Member.archived_at.is_(None))
        .order_by(Member.created_at.desc(), Member.id.asc())
        .limit(4)
    ).all()
    recent_member_ids = [member.id for member in recent_member_rows]
    goals_by_member: dict = {member_id: [] for member_id in recent_member_ids}
    if recent_member_ids:
        goal_rows = db.execute(
            select(MemberWorkoutGoal.member_id, MemberWorkoutGoal.goal)
            .where(MemberWorkoutGoal.member_id.in_(recent_member_ids))
            .order_by(MemberWorkoutGoal.member_id, MemberWorkoutGoal.goal)
        ).all()
        for member_id, goal in goal_rows:
            goals_by_member[member_id].append(goal.value if hasattr(goal, "value") else str(goal))

    recent_members = [
        {
            "id": member.id,
            "full_name": member.full_name,
            "goals": goals_by_member.get(member.id, []),
            "created_at": member.created_at,
        }
        for member in recent_member_rows
    ]

    return OverviewSummary(
        as_of_date=today,
        total_members=total_members,
        active_memberships=active_count,
        monthly_collections_paise=monthly_collections,
        expiring_in_7_days=expiring_count,
        membership_health={
            "active": active_count,
            "pending_payment": pending_count,
            "other": other_count,
            "total": membership_total,
        },
        revenue_buckets=revenue_buckets,
        upcoming_expiries=upcoming_expiries,
        recent_members=recent_members,
    )
