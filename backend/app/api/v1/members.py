from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.member import MemberCreate, MemberListResponse, MemberRead, MemberUpdate
from app.services.member_service import (
    MemberConflictError,
    MemberNotFoundError,
    MemberValidationError,
    archive_member,
    create_member,
    get_member,
    list_members,
    restore_member,
    update_member,
)

router = APIRouter(prefix="/members", tags=["members"])


def _raise_api_error(exc: Exception) -> None:
    if isinstance(exc, MemberNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, MemberConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, MemberValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=MemberRead, status_code=status.HTTP_201_CREATED, summary="Create a member")
def create_member_endpoint(payload: MemberCreate, db: Session = Depends(get_db)) -> MemberRead:
    try:
        return create_member(db, payload)
    except (MemberConflictError, MemberValidationError) as exc:
        _raise_api_error(exc)


@router.get("", response_model=MemberListResponse, summary="List members")
def list_members_endpoint(
    search: str | None = Query(default=None, max_length=120),
    archive_status: Literal["active", "archived", "all"] = Query(default="active"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> MemberListResponse:
    members, total = list_members(
        db,
        search=search,
        archive_status=archive_status,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size
    return MemberListResponse(
        items=members,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
        archive_status=archive_status,
    )


@router.get("/{member_id}", response_model=MemberRead, summary="Get a member")
def get_member_endpoint(member_id: UUID, db: Session = Depends(get_db)) -> MemberRead:
    try:
        return get_member(db, member_id)
    except MemberNotFoundError as exc:
        _raise_api_error(exc)


@router.patch("/{member_id}", response_model=MemberRead, summary="Update a member")
def update_member_endpoint(
    member_id: UUID,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
) -> MemberRead:
    try:
        return update_member(db, member_id, payload)
    except (MemberNotFoundError, MemberConflictError, MemberValidationError) as exc:
        _raise_api_error(exc)


@router.post("/{member_id}/archive", response_model=MemberRead, summary="Archive a member")
def archive_member_endpoint(member_id: UUID, db: Session = Depends(get_db)) -> MemberRead:
    try:
        return archive_member(db, member_id)
    except MemberNotFoundError as exc:
        _raise_api_error(exc)


@router.post("/{member_id}/restore", response_model=MemberRead, summary="Restore an archived member")
def restore_member_endpoint(member_id: UUID, db: Session = Depends(get_db)) -> MemberRead:
    try:
        return restore_member(db, member_id)
    except MemberNotFoundError as exc:
        _raise_api_error(exc)
