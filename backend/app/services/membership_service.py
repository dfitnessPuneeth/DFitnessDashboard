import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.owner_context import current_owner_id
from app.models.audit import AuditLog
from app.models.catalog import Membership, Plan
from app.models.enums import MembershipStatus, ReminderStatus
from app.models.member import Member
from app.models.messaging import WhatsAppReminder
from app.schemas.membership import MembershipCreate


GYM_TIMEZONE = ZoneInfo("Asia/Kolkata")


class MembershipNotFoundError(Exception):
    pass


class MembershipConflictError(Exception):
    pass


class MembershipValidationError(Exception):
    pass


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def gym_today() -> date:
    return datetime.now(GYM_TIMEZONE).date()


def calculate_end_date(start_date: date, duration_value: int, duration_unit: str) -> date:
    """Calculate an inclusive end date using the same clamping rule as the UI."""
    if duration_value <= 0:
        raise MembershipValidationError("Plan duration must be a positive whole number")

    if duration_unit == "day":
        return start_date + timedelta(days=duration_value - 1)

    months_to_add = duration_value if duration_unit == "month" else duration_value * 12
    month_index = start_date.month - 1 + months_to_add
    target_year = start_date.year + month_index // 12
    target_month = month_index % 12 + 1
    target_day = min(start_date.day, calendar.monthrange(target_year, target_month)[1])
    return date(target_year, target_month, target_day) - timedelta(days=1)


def _membership_query():
    return select(Membership)


def _get_membership_or_raise(db: Session, membership_id: UUID) -> Membership:
    membership = db.scalar(_membership_query().where(Membership.id == membership_id))
    if membership is None:
        raise MembershipNotFoundError(f"Membership {membership_id} was not found")
    return membership


def _audit_snapshot(membership: Membership) -> dict:
    return {
        "id": str(membership.id),
        "member_id": str(membership.member_id),
        "plan_id": str(membership.plan_id),
        "plan_name": membership.plan_name,
        "duration_value": membership.duration_value,
        "duration_unit": membership.duration_unit.value,
        "price_paise": membership.price,
        "start_date": membership.start_date.isoformat(),
        "end_date": membership.end_date.isoformat() if membership.end_date else None,
        "status": membership.status.value,
        "overlap_acknowledged": membership.overlap_acknowledged,
        "paid_at": membership.paid_at.isoformat() if membership.paid_at else None,
        "cancelled_at": membership.cancelled_at.isoformat() if membership.cancelled_at else None,
        "cancellation_reason": membership.cancellation_reason,
        "notes": membership.notes,
    }


def _record_audit(
    db: Session,
    *,
    membership: Membership,
    action: str,
    old_values: dict | None,
    new_values: dict | None,
) -> None:
    db.add(
        AuditLog(
            owner_id=current_owner_id(db),
            entity_type="membership",
            entity_id=membership.id,
            action=action,
            old_values=old_values,
            new_values=new_values,
        )
    )


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise MembershipConflictError(
            "The membership operation conflicts with an existing database constraint"
        ) from exc


def list_memberships(
    db: Session,
    *,
    search: str | None,
    member_id: UUID | None,
    membership_status: MembershipStatus | None,
    page: int,
    page_size: int,
) -> tuple[list[Membership], int]:
    filters = []
    if member_id is not None:
        filters.append(Membership.member_id == member_id)
    if membership_status is not None:
        filters.append(Membership.status == membership_status)

    cleaned_search = search.strip() if search else ""
    if cleaned_search:
        pattern = f"%{cleaned_search}%"
        filters.append(
            or_(
                Membership.plan_name.ilike(pattern),
                Member.full_name.ilike(pattern),
                Member.phone.ilike(pattern),
                Member.email.ilike(pattern),
            )
        )

    count_statement = (
        select(func.count())
        .select_from(Membership)
        .join(Member, Member.id == Membership.member_id)
        .where(*filters)
    )
    total = db.scalar(count_statement) or 0

    statement = (
        select(Membership)
        .join(Member, Member.id == Membership.member_id)
        .where(*filters)
        .order_by(Membership.created_at.desc(), Membership.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


def get_membership(db: Session, membership_id: UUID) -> Membership:
    return _get_membership_or_raise(db, membership_id)


def create_membership(db: Session, payload: MembershipCreate) -> Membership:
    if payload.start_date < gym_today():
        raise MembershipValidationError("Choose today or a future membership start date")

    # Lock the member row so two concurrent requests for the same member cannot
    # both pass the overlap check at the same time.
    member = db.scalar(
        select(Member)
        .where(Member.id == payload.member_id)
        .with_for_update()
    )
    if member is None or member.archived_at is not None:
        raise MembershipValidationError("Select an existing, non-archived member")

    plan = db.get(Plan, payload.plan_id)
    if plan is None or not plan.is_active:
        raise MembershipValidationError("Select an existing active plan")

    end_date = calculate_end_date(
        payload.start_date,
        plan.duration_value,
        plan.duration_unit.value,
    )

    overlaps = list(
        db.scalars(
            select(Membership).where(
                Membership.member_id == payload.member_id,
                Membership.status != MembershipStatus.cancelled,
                Membership.start_date <= end_date,
                or_(Membership.end_date.is_(None), Membership.end_date >= payload.start_date),
            )
        ).all()
    )
    if overlaps and not payload.overlap_acknowledged:
        raise MembershipConflictError(
            "This member already has a non-cancelled membership with overlapping dates. Review and acknowledge the overlap before continuing."
        )

    now = _now_utc()
    membership = Membership(
        member_id=member.id,
        plan_id=plan.id,
        # Preserve the values purchased at creation time; later plan edits do not
        # change a membership's commercial terms.
        plan_name=plan.name,
        duration_value=plan.duration_value,
        duration_unit=plan.duration_unit,
        price=plan.price_paise,
        start_date=payload.start_date,
        end_date=end_date,
        status=MembershipStatus.pending_payment,
        overlap_acknowledged=payload.overlap_acknowledged,
        paid_at=None,
        cancelled_at=None,
        cancellation_reason=None,
        notes=payload.notes,
        created_by=current_owner_id(db),
        created_at=now,
        updated_at=now,
    )
    db.add(membership)
    db.flush()
    _record_audit(
        db,
        membership=membership,
        action="created",
        old_values=None,
        new_values=_audit_snapshot(membership),
    )
    _commit(db)
    return _get_membership_or_raise(db, membership.id)


def cancel_membership(db: Session, membership_id: UUID, reason: str | None) -> Membership:
    membership = _get_membership_or_raise(db, membership_id)
    if membership.status == MembershipStatus.cancelled:
        return membership

    old_values = _audit_snapshot(membership)
    now = _now_utc()
    membership.status = MembershipStatus.cancelled
    membership.cancelled_at = now
    membership.cancellation_reason = reason
    # The existing database check requires paid_at iff status is 'paid'. A
    # successful payment, if any, remains separately recorded in payments.
    membership.paid_at = None
    membership.updated_at = now

    db.flush()
    reminder = db.scalar(
        select(WhatsAppReminder)
        .where(
            WhatsAppReminder.membership_id == membership.id,
            WhatsAppReminder.status.in_([ReminderStatus.queued, ReminderStatus.failed]),
        )
        .with_for_update()
    )
    if reminder is not None:
        reminder.status = ReminderStatus.skipped
        reminder.skip_reason = "Membership was cancelled."
        reminder.failure_reason = None
        reminder.updated_at = now
        db.flush()
    _record_audit(
        db,
        membership=membership,
        action="cancelled",
        old_values=old_values,
        new_values=_audit_snapshot(membership),
    )
    _commit(db)
    return _get_membership_or_raise(db, membership.id)
