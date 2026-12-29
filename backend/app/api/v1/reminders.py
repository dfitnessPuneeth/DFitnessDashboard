from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import ReminderStatus
from app.schemas.reminder import (
    ReminderListResponse,
    ReminderRead,
    ReminderRescheduleRequest,
    ReminderSkipRequest,
    ReminderSyncResponse,
)
from app.services.reminder_service import (
    ReminderConflictError,
    ReminderNotFoundError,
    ReminderValidationError,
    get_reminder,
    list_reminders,
    queue_reminder_again,
    reschedule_reminder,
    skip_reminder,
    sync_expiry_reminders,
)

router = APIRouter(prefix="/reminders", tags=["whatsapp reminders"])


def _raise_api_error(exc: Exception) -> None:
    if isinstance(exc, ReminderNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, ReminderConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, ReminderValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.post("/sync", response_model=ReminderSyncResponse, summary="Create missing reminders for paid memberships")
def sync_reminders_endpoint(db: Session = Depends(get_db)) -> ReminderSyncResponse:
    try:
        created, eligible = sync_expiry_reminders(db)
        return ReminderSyncResponse(created=created, eligible_memberships=eligible)
    except ReminderConflictError as exc:
        _raise_api_error(exc)


@router.get("", response_model=ReminderListResponse, summary="List WhatsApp expiry reminders")
def list_reminders_endpoint(
    search: Annotated[str | None, Query(max_length=120)] = None,
    reminder_status: ReminderStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ReminderListResponse:
    items, total = list_reminders(
        db,
        reminder_status=reminder_status,
        search=search,
        page=page,
        page_size=page_size,
    )
    return ReminderListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/{reminder_id}", response_model=ReminderRead, summary="Get a reminder")
def get_reminder_endpoint(reminder_id: UUID, db: Session = Depends(get_db)) -> ReminderRead:
    try:
        return get_reminder(db, reminder_id)
    except ReminderNotFoundError as exc:
        _raise_api_error(exc)


@router.patch("/{reminder_id}/reschedule", response_model=ReminderRead, summary="Reschedule a queued reminder")
def reschedule_reminder_endpoint(
    reminder_id: UUID,
    payload: ReminderRescheduleRequest,
    db: Session = Depends(get_db),
) -> ReminderRead:
    try:
        return reschedule_reminder(db, reminder_id, payload.reminder_date)
    except (ReminderNotFoundError, ReminderValidationError) as exc:
        _raise_api_error(exc)


@router.post("/{reminder_id}/skip", response_model=ReminderRead, summary="Skip a queued reminder")
def skip_reminder_endpoint(
    reminder_id: UUID,
    payload: ReminderSkipRequest,
    db: Session = Depends(get_db),
) -> ReminderRead:
    try:
        return skip_reminder(db, reminder_id, payload)
    except (ReminderNotFoundError, ReminderValidationError) as exc:
        _raise_api_error(exc)


@router.post("/{reminder_id}/queue", response_model=ReminderRead, summary="Queue an eligible failed or skipped reminder again")
def queue_reminder_endpoint(reminder_id: UUID, db: Session = Depends(get_db)) -> ReminderRead:
    try:
        return queue_reminder_again(db, reminder_id)
    except (ReminderNotFoundError, ReminderValidationError) as exc:
        _raise_api_error(exc)
