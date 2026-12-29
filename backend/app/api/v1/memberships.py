from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import MembershipStatus
from app.schemas.membership import (
    MembershipCancelRequest,
    MembershipCreate,
    MembershipListResponse,
    MembershipRead,
)
from app.services.membership_service import (
    MembershipConflictError,
    MembershipNotFoundError,
    MembershipValidationError,
    cancel_membership,
    create_membership,
    get_membership,
    list_memberships,
)

router = APIRouter(prefix="/memberships", tags=["memberships"])


def _raise_api_error(exc: Exception) -> None:
    if isinstance(exc, MembershipNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, MembershipConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, MembershipValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=MembershipRead, status_code=status.HTTP_201_CREATED, summary="Create a pending membership")
def create_membership_endpoint(
    payload: MembershipCreate,
    db: Session = Depends(get_db),
) -> MembershipRead:
    try:
        return create_membership(db, payload)
    except (MembershipConflictError, MembershipValidationError) as exc:
        _raise_api_error(exc)


@router.get("", response_model=MembershipListResponse, summary="List memberships")
def list_memberships_endpoint(
    search: Annotated[str | None, Query(max_length=120)] = None,
    member_id: UUID | None = None,
    membership_status: MembershipStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> MembershipListResponse:
    memberships, total = list_memberships(
        db,
        search=search,
        member_id=member_id,
        membership_status=membership_status,
        page=page,
        page_size=page_size,
    )
    return MembershipListResponse(
        items=memberships,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/{membership_id}", response_model=MembershipRead, summary="Get a membership")
def get_membership_endpoint(
    membership_id: UUID,
    db: Session = Depends(get_db),
) -> MembershipRead:
    try:
        return get_membership(db, membership_id)
    except MembershipNotFoundError as exc:
        _raise_api_error(exc)


@router.post("/{membership_id}/cancel", response_model=MembershipRead, summary="Cancel a membership")
def cancel_membership_endpoint(
    membership_id: UUID,
    payload: MembershipCancelRequest,
    db: Session = Depends(get_db),
) -> MembershipRead:
    try:
        return cancel_membership(db, membership_id, payload.reason)
    except (MembershipNotFoundError, MembershipConflictError) as exc:
        _raise_api_error(exc)
