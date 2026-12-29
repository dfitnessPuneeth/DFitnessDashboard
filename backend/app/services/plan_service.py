from typing import Literal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.owner_context import current_owner_id
from app.models.audit import AuditLog
from app.models.catalog import Plan
from app.schemas.plan import PlanCreate, PlanUpdate


class PlanNotFoundError(Exception):
    pass


class PlanConflictError(Exception):
    pass


def _get_plan_or_raise(db: Session, plan_id: UUID) -> Plan:
    plan = db.get(Plan, plan_id)
    if plan is None:
        raise PlanNotFoundError(f"Plan {plan_id} was not found")
    return plan


def _plan_snapshot(plan: Plan) -> dict:
    return {
        "id": str(plan.id),
        "name": plan.name,
        "description": plan.description,
        "duration_value": plan.duration_value,
        "duration_unit": plan.duration_unit.value,
        "price_paise": plan.price_paise,
        "is_active": plan.is_active,
    }


def _record_audit(
    db: Session,
    *,
    plan: Plan,
    action: str,
    old_values: dict | None,
    new_values: dict | None,
) -> None:
    db.add(
        AuditLog(
            owner_id=current_owner_id(db),
            entity_type="plan",
            entity_id=plan.id,
            action=action,
            old_values=old_values,
            new_values=new_values,
        )
    )


def _raise_conflict(exc: IntegrityError) -> PlanConflictError:
    detail = str(getattr(exc, "orig", exc)).lower()
    if "plans_name_key" in detail or "unique" in detail or "duplicate key" in detail:
        return PlanConflictError("A plan with this name already exists")
    return PlanConflictError("The operation conflicts with a database constraint")


def _flush_or_raise(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise _raise_conflict(exc) from exc


def _commit_or_raise(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _raise_conflict(exc) from exc


def list_plans(
    db: Session,
    *,
    search: str | None,
    is_active: bool | None,
    page: int,
    page_size: int,
) -> tuple[list[Plan], int]:
    filters = []
    if is_active is not None:
        filters.append(Plan.is_active.is_(is_active))

    cleaned_search = search.strip() if search else ""
    if cleaned_search:
        pattern = f"%{cleaned_search}%"
        filters.append(
            or_(
                Plan.name.ilike(pattern),
                Plan.description.ilike(pattern),
            )
        )

    total = db.scalar(select(func.count()).select_from(Plan).where(*filters)) or 0
    statement = (
        select(Plan)
        .where(*filters)
        .order_by(Plan.created_at.desc(), Plan.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


def get_plan(db: Session, plan_id: UUID) -> Plan:
    return _get_plan_or_raise(db, plan_id)


def create_plan(db: Session, payload: PlanCreate) -> Plan:
    plan = Plan(**payload.model_dump())
    db.add(plan)
    _flush_or_raise(db)
    _record_audit(
        db,
        plan=plan,
        action="created",
        old_values=None,
        new_values=_plan_snapshot(plan),
    )
    _commit_or_raise(db)
    return _get_plan_or_raise(db, plan.id)


def update_plan(db: Session, plan_id: UUID, payload: PlanUpdate) -> Plan:
    plan = _get_plan_or_raise(db, plan_id)
    provided = payload.model_dump(exclude_unset=True)
    if not provided:
        return plan

    old_values = _plan_snapshot(plan)
    for field, value in provided.items():
        setattr(plan, field, value)

    _flush_or_raise(db)
    _record_audit(
        db,
        plan=plan,
        action="updated",
        old_values=old_values,
        new_values=_plan_snapshot(plan),
    )
    _commit_or_raise(db)
    return _get_plan_or_raise(db, plan.id)
