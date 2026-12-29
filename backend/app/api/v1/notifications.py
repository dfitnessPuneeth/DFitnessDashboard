from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import NotificationType
from app.schemas.notification import (
    MarkAllReadResponse,
    NotificationListResponse,
    NotificationRead,
)
from app.services.notification_service import (
    NotificationNotFoundError,
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListResponse, summary="List owner notifications")
def list_notifications_endpoint(
    unread_only: bool = False,
    notification_type: NotificationType | None = Query(default=None, alias="type"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> NotificationListResponse:
    items, total, unread_total = list_notifications(
        db,
        unread_only=unread_only,
        notification_type=notification_type.value if notification_type else None,
        page=page,
        page_size=page_size,
    )
    return NotificationListResponse(
        items=items,
        total=total,
        unread_total=unread_total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.patch("/{notification_id}/read", response_model=NotificationRead, summary="Mark one notification as read")
def mark_notification_read_endpoint(
    notification_id: UUID,
    db: Session = Depends(get_db),
) -> NotificationRead:
    try:
        return mark_notification_read(db, notification_id)
    except NotificationNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/read-all", response_model=MarkAllReadResponse, summary="Mark all notifications as read")
def mark_all_notifications_read_endpoint(db: Session = Depends(get_db)) -> MarkAllReadResponse:
    return mark_all_notifications_read(db)
