from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.messaging import OwnerNotification
from app.schemas.notification import MarkAllReadResponse


class NotificationNotFoundError(Exception):
    pass


def list_notifications(
    db: Session,
    *,
    unread_only: bool,
    notification_type: str | None,
    page: int,
    page_size: int,
) -> tuple[list[OwnerNotification], int, int]:
    filters = []
    if unread_only:
        filters.append(OwnerNotification.read_at.is_(None))
    if notification_type:
        filters.append(OwnerNotification.type == notification_type)

    total = db.scalar(select(func.count()).select_from(OwnerNotification).where(*filters)) or 0
    unread_total = db.scalar(
        select(func.count()).select_from(OwnerNotification).where(OwnerNotification.read_at.is_(None))
    ) or 0
    statement = (
        select(OwnerNotification)
        .where(*filters)
        .order_by(OwnerNotification.created_at.desc(), OwnerNotification.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total, unread_total


def mark_notification_read(db: Session, notification_id: UUID) -> OwnerNotification:
    notification = db.scalar(
        select(OwnerNotification).where(OwnerNotification.id == notification_id).with_for_update()
    )
    if notification is None:
        raise NotificationNotFoundError(f"Notification {notification_id} was not found")
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)
    return notification


def mark_all_notifications_read(db: Session) -> MarkAllReadResponse:
    now = datetime.now(timezone.utc)
    updated = db.query(OwnerNotification).filter(OwnerNotification.read_at.is_(None)).update(
        {OwnerNotification.read_at: now}, synchronize_session=False
    )
    db.commit()
    return MarkAllReadResponse(updated=updated, read_at=now)
