from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.owner_context import current_owner_id
from app.models.audit import AuditLog
from app.models.enums import WorkoutGoal
from app.models.member import Member, MemberWorkoutGoal
from app.schemas.member import MemberCreate, MemberUpdate


class MemberNotFoundError(Exception):
    pass


class MemberConflictError(Exception):
    pass


class MemberValidationError(Exception):
    pass


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _member_query():
    return select(Member).options(selectinload(Member.workout_goals))


def _get_member_or_raise(db: Session, member_id: UUID) -> Member:
    member = db.scalar(_member_query().where(Member.id == member_id))
    if member is None:
        raise MemberNotFoundError(f"Member {member_id} was not found")
    return member


def _audit_snapshot(member: Member) -> dict:
    """Keep audit data useful while excluding health and emergency-contact details."""
    return {
        "id": str(member.id),
        "full_name": member.full_name,
        "phone": member.phone,
        "email": member.email,
        "goals": [goal.value for goal in member.goals],
        "archived_at": member.archived_at.isoformat() if member.archived_at else None,
    }


def _record_audit(
    db: Session,
    *,
    member: Member,
    action: str,
    old_values: dict | None,
    new_values: dict | None,
) -> None:
    db.add(
        AuditLog(
            owner_id=current_owner_id(db),
            entity_type="member",
            entity_id=member.id,
            action=action,
            old_values=old_values,
            new_values=new_values,
        )
    )


def _flush_or_raise(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        detail = str(getattr(exc, "orig", exc)).lower()
        if "uq_members_phone" in detail or "members_phone_key" in detail or "phone" in detail:
            raise MemberConflictError("A member with this phone number already exists") from exc
        raise MemberConflictError("The operation conflicts with a database constraint") from exc


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        detail = str(getattr(exc, "orig", exc)).lower()
        if "uq_members_phone" in detail or "members_phone_key" in detail or "phone" in detail:
            raise MemberConflictError("A member with this phone number already exists") from exc
        raise MemberConflictError("The operation conflicts with a database constraint") from exc


def create_member(db: Session, payload: MemberCreate) -> Member:
    now = _now_utc()
    values = payload.model_dump(exclude={"goals", "health_consent"})
    values["health_consent_at"] = now if payload.health_consent else None
    values["whatsapp_opt_in_at"] = now if payload.whatsapp_opt_in else None

    member = Member(**values)
    member.workout_goals = [MemberWorkoutGoal(goal=goal) for goal in payload.goals]
    db.add(member)
    _flush_or_raise(db)

    _record_audit(
        db,
        member=member,
        action="created",
        old_values=None,
        new_values=_audit_snapshot(member),
    )
    _commit(db)
    return _get_member_or_raise(db, member.id)


def list_members(
    db: Session,
    *,
    search: str | None,
    archive_status: Literal["active", "archived", "all"],
    page: int,
    page_size: int,
) -> tuple[list[Member], int]:
    filters = []
    if archive_status == "active":
        filters.append(Member.archived_at.is_(None))
    elif archive_status == "archived":
        filters.append(Member.archived_at.is_not(None))

    cleaned_search = search.strip() if search else ""
    if cleaned_search:
        pattern = f"%{cleaned_search}%"
        filters.append(
            or_(
                Member.full_name.ilike(pattern),
                Member.phone.ilike(pattern),
                Member.email.ilike(pattern),
            )
        )

    total = db.scalar(select(func.count()).select_from(Member).where(*filters)) or 0
    statement = (
        _member_query()
        .where(*filters)
        .order_by(Member.created_at.desc(), Member.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    members = list(db.scalars(statement).all())
    return members, total


def get_member(db: Session, member_id: UUID) -> Member:
    return _get_member_or_raise(db, member_id)


def update_member(db: Session, member_id: UUID, payload: MemberUpdate) -> Member:
    member = _get_member_or_raise(db, member_id)
    old_values = _audit_snapshot(member)

    provided = payload.model_dump(exclude_unset=True)
    if not provided:
        return member

    has_health_consent = "health_consent" in provided
    health_consent = provided.pop("health_consent", None)
    goals = provided.pop("goals", None) if "goals" in provided else None
    goals_were_provided = "goals" in payload.model_fields_set

    new_health_notes = provided.get("health_notes", member.health_notes)
    if has_health_consent:
        if health_consent:
            if member.health_consent_at is None:
                member.health_consent_at = _now_utc()
        else:
            if new_health_notes and new_health_notes.strip():
                raise MemberValidationError(
                    "Remove health notes before withdrawing health-data consent"
                )
            member.health_consent_at = None
    elif new_health_notes and new_health_notes.strip() and member.health_consent_at is None:
        raise MemberValidationError(
            "Explicit health consent is required before storing health notes"
        )

    if "whatsapp_opt_in" in provided:
        new_opt_in = provided.pop("whatsapp_opt_in")
        member.whatsapp_opt_in = new_opt_in
        if new_opt_in:
            if member.whatsapp_opt_in_at is None:
                member.whatsapp_opt_in_at = _now_utc()
        else:
            member.whatsapp_opt_in_at = None

    for field, value in provided.items():
        setattr(member, field, value)

    if goals_were_provided:
        member.workout_goals = [MemberWorkoutGoal(goal=goal) for goal in goals]

    _flush_or_raise(db)
    _record_audit(
        db,
        member=member,
        action="updated",
        old_values=old_values,
        new_values=_audit_snapshot(member),
    )
    _commit(db)
    return _get_member_or_raise(db, member.id)


def archive_member(db: Session, member_id: UUID) -> Member:
    member = _get_member_or_raise(db, member_id)
    if member.archived_at is not None:
        return member

    old_values = _audit_snapshot(member)
    member.archived_at = _now_utc()
    _flush_or_raise(db)
    _record_audit(
        db,
        member=member,
        action="archived",
        old_values=old_values,
        new_values=_audit_snapshot(member),
    )
    _commit(db)
    return _get_member_or_raise(db, member.id)


def restore_member(db: Session, member_id: UUID) -> Member:
    member = _get_member_or_raise(db, member_id)
    if member.archived_at is None:
        return member

    old_values = _audit_snapshot(member)
    member.archived_at = None
    _flush_or_raise(db)
    _record_audit(
        db,
        member=member,
        action="restored",
        old_values=old_values,
        new_values=_audit_snapshot(member),
    )
    _commit(db)
    return _get_member_or_raise(db, member.id)
