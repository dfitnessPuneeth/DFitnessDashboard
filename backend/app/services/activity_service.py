from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import and_, cast, func, or_, select
from sqlalchemy.orm import Session

from app.core.owner_context import current_owner_id
from app.models.audit import AuditLog
from app.schemas.activity import ActivityActionGroup, ActivityEntityType

GYM_TZ = ZoneInfo("Asia/Kolkata")
ENTITY_MAP = {
    "member": "member",
    "plan": "plan",
    "membership": "membership",
    "payment": "payment",
    "reminder": "reminder",
    "whatsapp_reminder": "reminder",
}

# Audit snapshots may contain contact details, notes, or provider diagnostics.
# Only expose operational fields in the Activity Log response.
SAFE_FIELDS = {
    "member": {"status", "archived_at", "created_at", "updated_at"},
    "plan": {"name", "duration_value", "duration_unit", "price_paise", "is_active"},
    "membership": {"plan_name", "start_date", "end_date", "status", "price_paise", "paid_at", "cancelled_at"},
    "payment": {"status", "method", "amount_paise", "paid_at", "created_at"},
    "reminder": {"status", "reminder_date", "attempts", "sent_at", "delivered_at"},
}


def normalize_action(action: str) -> ActivityActionGroup:
    value = action.lower()
    if value in {"created", "create"}:
        return "created"
    if value in {"deleted", "delete", "removed"}:
        return "deleted"
    return "updated"


def safe_values(entity_type: str, values: dict[str, Any] | None) -> dict[str, Any] | None:
    if not values:
        return None
    allowed = SAFE_FIELDS.get(entity_type, set())
    result = {key: value for key, value in values.items() if key in allowed}
    return result or None


def activity_summary(entity_type: str, action: str) -> str:
    entity = ENTITY_MAP.get(entity_type, "record")
    verb = {
        "created": "Created",
        "updated": "Updated",
        "deleted": "Deleted",
        "cancelled": "Cancelled",
        "payment_succeeded": "Marked payment successful for",
        "archived": "Archived",
        "restored": "Restored",
        "rescheduled": "Rescheduled",
        "skipped": "Skipped",
        "queued": "Queued",
    }.get(action.lower(), "Changed")
    return f"{verb} {entity}"


def list_activity(
    db: Session,
    *,
    entity_type: ActivityEntityType | None,
    action: ActivityActionGroup | None,
    from_date: date | None,
    to_date: date | None,
    page: int,
    page_size: int,
) -> tuple[list[dict[str, Any]], int]:
    owner_id = current_owner_id(db)
    criteria = [AuditLog.owner_id == owner_id] if owner_id is not None else [AuditLog.owner_id.is_(None)]
    if entity_type:
        if entity_type == "reminder":
            criteria.append(AuditLog.entity_type.in_(("reminder", "whatsapp_reminder")))
        else:
            criteria.append(AuditLog.entity_type == entity_type)
    if action:
        if action == "created":
            criteria.append(AuditLog.action.in_(("created", "create")))
        elif action == "deleted":
            criteria.append(AuditLog.action.in_(("deleted", "delete", "removed")))
        else:
            criteria.append(AuditLog.action.notin_(("created", "create", "deleted", "delete", "removed")))
    if from_date:
        start = datetime.combine(from_date, time.min, tzinfo=GYM_TZ).astimezone(ZoneInfo("UTC"))
        criteria.append(AuditLog.created_at >= start)
    if to_date:
        end = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=GYM_TZ).astimezone(ZoneInfo("UTC"))
        criteria.append(AuditLog.created_at < end)

    total = int(db.scalar(select(func.count()).select_from(AuditLog).where(*criteria)) or 0)
    rows = db.scalars(
        select(AuditLog).where(*criteria)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = []
    for row in rows:
        normalized_entity = ENTITY_MAP.get(row.entity_type, "member")
        items.append({
            "id": row.id,
            "entity_type": normalized_entity,
            "entity_id": str(row.entity_id),
            "action": normalize_action(row.action),
            "summary": activity_summary(row.entity_type, row.action),
            "old_values": safe_values(normalized_entity, row.old_values),
            "new_values": safe_values(normalized_entity, row.new_values),
            "created_at": row.created_at,
        })
    return items, total
