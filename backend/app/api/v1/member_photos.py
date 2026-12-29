from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import UUID, uuid4
import re

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from starlette.responses import Response

from app.core.owner_context import current_owner_id
from app.db.session import get_db
from app.models.audit import AuditLog
from app.models.member import Member
from app.schemas.member_photo import MemberPhotoRead
from app.services.member_photo_service import (
    MAX_MEMBER_PHOTO_UPLOAD_BYTES,
    MemberPhotoValidationError,
    normalise_member_photo,
)
from app.services.member_service import MemberNotFoundError, get_member
from app.storage.google_drive import (
    GoogleDriveConfigurationError,
    GoogleDriveStorage,
    GoogleDriveStorageError,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/members", tags=["member photos"])


def _get_member(db: Session, member_id: UUID) -> Member:
    try:
        return get_member(db, member_id)
    except MemberNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found") from exc


def _managed_photo_key(member: Member) -> str | None:
    # Google Drive file IDs are opaque identifiers, never public URLs or paths.
    file_id = member.photo_path
    if file_id and len(file_id) <= 200 and re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
        return file_id
    return None


def _storage_or_503(db: Session) -> GoogleDriveStorage:
    owner_id = current_owner_id(db)
    if owner_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="A verified gym owner session is required.")
    return GoogleDriveStorage(db, owner_id)


def _storage_error(exc: Exception) -> HTTPException:
    if isinstance(exc, GoogleDriveConfigurationError):
        detail = str(exc)
    else:
        detail = "Google Drive is temporarily unavailable. Reconnect it in Settings if the problem persists."
    return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail)


@router.put(
    "/{member_id}/photo",
    response_model=MemberPhotoRead,
    summary="Upload or replace a member profile photo",
)
async def upload_member_photo(
    member_id: UUID,
    file: UploadFile = File(..., description="JPEG, PNG or WebP image; maximum 5 MB"),
    db: Session = Depends(get_db),
) -> MemberPhotoRead:
    member = _get_member(db, member_id)
    if member.archived_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Restore this member before changing their photo")

    raw = await file.read(MAX_MEMBER_PHOTO_UPLOAD_BYTES + 1)
    if len(raw) > MAX_MEMBER_PHOTO_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="The original image must be 5 MB or smaller")
    try:
        webp_bytes = normalise_member_photo(raw)
    except MemberPhotoValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    finally:
        await file.close()

    old_key = _managed_photo_key(member)
    new_file_name = f"member-{member.id}-{uuid4().hex}.webp"
    storage = _storage_or_503(db)
    try:
        new_key = storage.put(new_file_name, webp_bytes, "image/webp")
    except (GoogleDriveConfigurationError, GoogleDriveStorageError) as exc:
        raise _storage_error(exc) from exc

    old_size = member.photo_size_bytes
    now = datetime.now(timezone.utc)
    member.photo_path = new_key
    member.photo_content_type = "image/webp"
    member.photo_size_bytes = len(webp_bytes)
    member.photo_updated_at = now
    db.add(
        AuditLog(
            owner_id=current_owner_id(db),
            entity_type="member",
            entity_id=member.id,
            action="photo_uploaded",
            old_values={"photo_size_bytes": old_size} if old_key else None,
            new_values={"photo_content_type": "image/webp", "photo_size_bytes": len(webp_bytes)},
        )
    )
    try:
        db.commit()
        db.refresh(member)
    except Exception:
        db.rollback()
        try:
            storage.delete(new_key)
        except Exception:
            logger.exception("Failed to clean up a Google Drive photo after a database commit error")
        raise

    if old_key and old_key != new_key:
        try:
            storage.delete(old_key)
        except GoogleDriveStorageError:
            # The new DB reference is already committed. Do not report upload as
            # failed; a stale old object is preferable to a broken current photo.
            logger.warning("Old Google Drive member photo could not be deleted: member_id=%s", member.id)

    return MemberPhotoRead.model_validate(member)


@router.get("/{member_id}/photo", summary="Retrieve a member profile photo")
def get_member_photo(member_id: UUID, db: Session = Depends(get_db)) -> Response:
    member = _get_member(db, member_id)
    key = _managed_photo_key(member)
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="This member has no profile photo")

    try:
        content = _storage_or_503(db).get(key)
    except (GoogleDriveConfigurationError, GoogleDriveStorageError) as exc:
        raise _storage_error(exc) from exc
    if content is None:
        logger.error("Member photo metadata points to a missing Google Drive object: member_id=%s", member.id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="The member photo could not be found")

    return Response(
        content=content,
        media_type="image/webp",
        headers={
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.delete("/{member_id}/photo", status_code=status.HTTP_204_NO_CONTENT, summary="Remove a member profile photo")
def delete_member_photo(member_id: UUID, db: Session = Depends(get_db)) -> Response:
    member = _get_member(db, member_id)
    old_key = _managed_photo_key(member)
    if not member.photo_path:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    old_size = member.photo_size_bytes
    member.photo_path = None
    member.photo_content_type = None
    member.photo_size_bytes = None
    member.photo_updated_at = None
    db.add(
        AuditLog(
            owner_id=current_owner_id(db),
            entity_type="member",
            entity_id=member.id,
            action="photo_deleted",
            old_values={"photo_size_bytes": old_size},
            new_values=None,
        )
    )
    db.commit()

    if old_key:
        try:
            _storage_or_503(db).delete(old_key)
        except (GoogleDriveConfigurationError, GoogleDriveStorageError):
            # Metadata is already cleared, so the removed image is no longer
            # accessible through the API. Log a possible orphan for later cleanup.
            logger.warning("Deleted member photo metadata but Google Drive object cleanup failed: member_id=%s", member.id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
