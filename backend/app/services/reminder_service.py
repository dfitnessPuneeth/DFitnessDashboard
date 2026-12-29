from datetime import date, datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.owner_context import current_owner_id
from app.models.audit import AuditLog
from app.models.catalog import Membership
from app.models.enums import MembershipStatus, ReminderStatus
from app.models.gym import GymSetting
from app.models.member import Member
from app.models.messaging import WhatsAppReminder
from app.schemas.reminder import ReminderSkipRequest

GYM_TIMEZONE = ZoneInfo("Asia/Kolkata")
DEFAULT_TEMPLATE_NAME = "membership_expiry_reminder"


class ReminderNotFoundError(Exception):
    pass


class ReminderConflictError(Exception):
    pass


class ReminderValidationError(Exception):
    pass


def gym_today() -> date:
    return datetime.now(GYM_TIMEZONE).date()


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _reminder_days_before(db: Session) -> int:
    settings_row = db.scalar(select(GymSetting).where(GymSetting.id == 1))
    return settings_row.reminder_days_before if settings_row else 2


def _skip_reason(member: Member | None) -> str | None:
    if member is None:
        return "Member record could not be found."
    if member.archived_at is not None:
        return "Member is archived."
    if not member.whatsapp_opt_in:
        return "Member has not opted in to WhatsApp messages."
    if not member.phone:
        return "Member has no WhatsApp phone number."
    return None


def create_expiry_reminder_if_missing(
    db: Session,
    membership: Membership,
    member: Member | None = None,
) -> WhatsAppReminder | None:
    """Create the one allowed reminder record for a paid, unexpired membership.

    This only queues a record. It never sends a WhatsApp message.
    The caller owns the transaction and commits it with the triggering operation.
    """
    if membership.status != MembershipStatus.paid or membership.end_date is None:
        return None
    if membership.end_date < gym_today():
        return None

    existing = db.scalar(
        select(WhatsAppReminder).where(WhatsAppReminder.membership_id == membership.id)
    )
    if existing is not None:
        return existing

    member = member or db.get(Member, membership.member_id)
    reason = _skip_reason(member)
    now = _now_utc()
    reminder = WhatsAppReminder(
        membership_id=membership.id,
        reminder_date=membership.end_date - timedelta(days=_reminder_days_before(db)),
        phone=member.phone if member else "",
        template_name=DEFAULT_TEMPLATE_NAME,
        status=ReminderStatus.skipped if reason else ReminderStatus.queued,
        attempts=0,
        skip_reason=reason,
        created_at=now,
        updated_at=now,
    )
    try:
        # The savepoint prevents a concurrent sync request from rolling back the
        # payment/membership transaction that triggered this reminder.
        with db.begin_nested():
            db.add(reminder)
            db.flush()
            _record_reminder_audit(db, reminder, "created", None)
            db.flush()
        return reminder
    except IntegrityError:
        existing = db.scalar(
            select(WhatsAppReminder).where(WhatsAppReminder.membership_id == membership.id)
        )
        if existing is not None:
            return None
        raise


def sync_expiry_reminders(db: Session) -> tuple[int, int]:
    """Idempotently backfill expiry reminder records for existing paid memberships."""
    candidates = list(
        db.scalars(
            select(Membership).where(
                Membership.status == MembershipStatus.paid,
                Membership.end_date.is_not(None),
                Membership.end_date >= gym_today(),
            )
        ).all()
    )
    created = 0
    for membership in candidates:
        existing = db.scalar(
            select(WhatsAppReminder.id).where(WhatsAppReminder.membership_id == membership.id)
        )
        if existing is not None:
            continue
        reminder = create_expiry_reminder_if_missing(db, membership)
        if reminder is not None:
            created += 1
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ReminderConflictError("Reminder synchronization conflicted with another request; retry it") from exc
    return created, len(candidates)


def _reminder_snapshot(reminder: WhatsAppReminder) -> dict:
    return {
        "id": str(reminder.id),
        "membership_id": str(reminder.membership_id),
        "reminder_date": reminder.reminder_date.isoformat(),
        "phone": reminder.phone,
        "status": reminder.status.value,
        "attempts": reminder.attempts,
        "failure_reason": reminder.failure_reason,
        "skip_reason": reminder.skip_reason,
    }


def _record_reminder_audit(
    db: Session,
    reminder: WhatsAppReminder,
    action: str,
    old_values: dict | None,
) -> None:
    db.add(
        AuditLog(
            owner_id=current_owner_id(db),
            entity_type="whatsapp_reminder",
            entity_id=reminder.id,
            action=action,
            old_values=old_values,
            new_values=_reminder_snapshot(reminder),
        )
    )


def list_reminders(
    db: Session,
    *,
    reminder_status: ReminderStatus | None,
    search: str | None,
    page: int,
    page_size: int,
) -> tuple[list[WhatsAppReminder], int]:
    filters = []
    if reminder_status is not None:
        filters.append(WhatsAppReminder.status == reminder_status)
    cleaned = search.strip() if search else ""
    if cleaned:
        pattern = f"%{cleaned}%"
        filters.append(
            or_(
                WhatsAppReminder.phone.ilike(pattern),
                WhatsAppReminder.template_name.ilike(pattern),
                Membership.plan_name.ilike(pattern),
                Member.full_name.ilike(pattern),
                Member.phone.ilike(pattern),
            )
        )
    base = (
        select(WhatsAppReminder)
        .join(Membership, Membership.id == WhatsAppReminder.membership_id)
        .join(Member, Member.id == Membership.member_id)
        .where(*filters)
    )
    total = db.scalar(
        select(func.count()).select_from(
            base.with_only_columns(WhatsAppReminder.id).order_by(None).subquery()
        )
    ) or 0
    statement = (
        base.order_by(WhatsAppReminder.reminder_date.asc(), WhatsAppReminder.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


def get_reminder(db: Session, reminder_id: UUID) -> WhatsAppReminder:
    reminder = db.get(WhatsAppReminder, reminder_id)
    if reminder is None:
        raise ReminderNotFoundError(f"Reminder {reminder_id} was not found")
    return reminder


def reschedule_reminder(db: Session, reminder_id: UUID, reminder_date: date) -> WhatsAppReminder:
    reminder = db.scalar(
        select(WhatsAppReminder).where(WhatsAppReminder.id == reminder_id).with_for_update()
    )
    if reminder is None:
        raise ReminderNotFoundError(f"Reminder {reminder_id} was not found")
    old_values = _reminder_snapshot(reminder)
    if reminder.status not in (ReminderStatus.queued, ReminderStatus.failed):
        raise ReminderValidationError("Only queued or failed reminders can be rescheduled")
    if reminder_date < gym_today():
        raise ReminderValidationError("Choose today or a future reminder date")
    membership = db.get(Membership, reminder.membership_id)
    member = db.get(Member, membership.member_id) if membership else None
    if membership is None or membership.status != MembershipStatus.paid:
        raise ReminderValidationError("Only reminders for paid memberships can be rescheduled")
    if membership.end_date is None or membership.end_date < gym_today():
        raise ReminderValidationError("This membership has already expired")
    if reminder_date > membership.end_date:
        raise ReminderValidationError("Reminder date cannot be later than the membership expiry date")
    reason = _skip_reason(member)
    if reason:
        raise ReminderValidationError(reason)

    reminder.reminder_date = reminder_date
    reminder.phone = member.phone
    reminder.status = ReminderStatus.queued
    reminder.failure_reason = None
    reminder.skip_reason = None
    reminder.updated_at = _now_utc()
    db.flush()
    _record_reminder_audit(db, reminder, "rescheduled", old_values)
    db.commit()
    db.refresh(reminder)
    return reminder


def skip_reminder(db: Session, reminder_id: UUID, request: ReminderSkipRequest) -> WhatsAppReminder:
    reminder = db.scalar(
        select(WhatsAppReminder).where(WhatsAppReminder.id == reminder_id).with_for_update()
    )
    if reminder is None:
        raise ReminderNotFoundError(f"Reminder {reminder_id} was not found")
    old_values = _reminder_snapshot(reminder)
    if reminder.status not in (ReminderStatus.queued, ReminderStatus.failed):
        raise ReminderValidationError("Only queued or failed reminders can be skipped")
    reminder.status = ReminderStatus.skipped
    reminder.skip_reason = request.reason
    reminder.failure_reason = None
    reminder.updated_at = _now_utc()
    db.flush()
    _record_reminder_audit(db, reminder, "skipped", old_values)
    db.commit()
    db.refresh(reminder)
    return reminder


def queue_reminder_again(db: Session, reminder_id: UUID) -> WhatsAppReminder:
    reminder = db.scalar(
        select(WhatsAppReminder).where(WhatsAppReminder.id == reminder_id).with_for_update()
    )
    if reminder is None:
        raise ReminderNotFoundError(f"Reminder {reminder_id} was not found")
    old_values = _reminder_snapshot(reminder)
    if reminder.status not in (ReminderStatus.failed, ReminderStatus.skipped):
        raise ReminderValidationError("Only failed or skipped reminders can be queued again")

    membership = db.get(Membership, reminder.membership_id)
    member = db.get(Member, membership.member_id) if membership else None
    if membership is None or membership.status != MembershipStatus.paid:
        raise ReminderValidationError("Only paid memberships can be queued for expiry reminders")
    if membership.end_date is None or membership.end_date < gym_today():
        raise ReminderValidationError("This membership has already expired")
    reason = _skip_reason(member)
    if reason:
        raise ReminderValidationError(reason)

    reminder.status = ReminderStatus.queued
    reminder.phone = member.phone
    reminder.failure_reason = None
    reminder.skip_reason = None
    reminder.updated_at = _now_utc()
    db.flush()
    _record_reminder_audit(db, reminder, "queued_again", old_values)
    db.commit()
    db.refresh(reminder)
    return reminder
