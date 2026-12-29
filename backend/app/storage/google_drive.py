from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone
from io import BytesIO
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.google_drive import OwnerGoogleDriveIntegration

logger = logging.getLogger(__name__)
DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file"
_TOKEN_URI = "https://oauth2.googleapis.com/token"

# Small process-local cache avoids refreshing an access token for every avatar
# displayed on the Members page. Refresh tokens remain encrypted in PostgreSQL.
_CLIENT_CACHE: dict[tuple[str, str], tuple[datetime, object]] = {}
_CACHE_LOCK = threading.Lock()


def clear_google_drive_cache(owner_id: UUID) -> None:
    with _CACHE_LOCK:
        for cache_key in [key for key in _CLIENT_CACHE if key[0] == str(owner_id)]:
            _CLIENT_CACHE.pop(cache_key, None)


class GoogleDriveConfigurationError(RuntimeError):
    pass


class GoogleDriveStorageError(RuntimeError):
    pass


def _fernet() -> Fernet:
    key = settings.google_drive_token_encryption_key
    if not key:
        raise GoogleDriveConfigurationError(
            "Google Drive token encryption is not configured. Set GOOGLE_DRIVE_TOKEN_ENCRYPTION_KEY."
        )
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise GoogleDriveConfigurationError(
            "GOOGLE_DRIVE_TOKEN_ENCRYPTION_KEY must be a valid Fernet key."
        ) from exc


def encrypt_refresh_token(token: str) -> str:
    return _fernet().encrypt(token.encode("utf-8")).decode("ascii")


def decrypt_refresh_token(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, UnicodeEncodeError) as exc:
        raise GoogleDriveConfigurationError(
            "The stored Google Drive token cannot be decrypted. Check the token encryption key."
        ) from exc


class GoogleDriveStorage:
    def __init__(self, db: Session, owner_id: UUID):
        self.db = db
        self.owner_id = owner_id

    def _integration(self) -> OwnerGoogleDriveIntegration:
        integration = self.db.get(OwnerGoogleDriveIntegration, self.owner_id)
        if not integration or not integration.refresh_token_encrypted or not integration.folder_id:
            raise GoogleDriveConfigurationError(
                "Google Drive is not connected. Connect the gym owner's Google account in Settings."
            )
        if not settings.google_drive_client_id or not settings.google_drive_client_secret:
            raise GoogleDriveConfigurationError(
                "Google Drive OAuth credentials are not configured in backend/.env."
            )
        return integration

    def _service(self):
        integration = self._integration()
        cache_key = (str(self.owner_id), integration.refresh_token_encrypted or "")
        now = datetime.now(timezone.utc)
        with _CACHE_LOCK:
            cached = _CLIENT_CACHE.get(cache_key)
            if cached and cached[0] > now:
                return cached[1], integration.folder_id

        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        refresh_token = decrypt_refresh_token(integration.refresh_token_encrypted or "")
        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri=_TOKEN_URI,
            client_id=settings.google_drive_client_id,
            client_secret=settings.google_drive_client_secret,
            scopes=[DRIVE_FILE_SCOPE],
        )
        try:
            credentials.refresh(Request())
            drive_service = build("drive", "v3", credentials=credentials, cache_discovery=False)
        except Exception as exc:
            logger.exception("Google Drive credentials could not be refreshed or API client initialised")
            raise GoogleDriveStorageError(
                "Google Drive access is unavailable. Reconnect Google Drive from Settings and try again."
            ) from exc

        with _CACHE_LOCK:
            _CLIENT_CACHE[cache_key] = (now + timedelta(minutes=45), drive_service)
        return drive_service, integration.folder_id

    def put(self, file_name: str, content: bytes, content_type: str) -> str:
        from googleapiclient.http import MediaIoBaseUpload

        drive, folder_id = self._service()
        try:
            media = MediaIoBaseUpload(BytesIO(content), mimetype=content_type, resumable=False)
            result = drive.files().create(
                body={
                    "name": file_name,
                    "mimeType": content_type,
                    "parents": [folder_id],
                },
                media_body=media,
                fields="id",
            ).execute()
            file_id = result.get("id")
            if not file_id:
                raise GoogleDriveStorageError("Google Drive did not return a file ID.")
            return str(file_id)
        except GoogleDriveStorageError:
            raise
        except Exception as exc:
            clear_google_drive_cache(self.owner_id)
            logger.exception("Google Drive member photo upload failed")
            raise GoogleDriveStorageError("Google Drive could not save the member photo.") from exc

    def get(self, file_id: str) -> bytes | None:
        from googleapiclient.errors import HttpError

        drive, _ = self._service()
        try:
            result = drive.files().get_media(fileId=file_id).execute()
            return bytes(result)
        except HttpError as exc:
            if getattr(exc, "status_code", None) == 404 or getattr(exc, "resp", None) and getattr(exc.resp, "status", None) == 404:
                return None
            clear_google_drive_cache(self.owner_id)
            logger.exception("Google Drive member photo download failed")
            raise GoogleDriveStorageError("Google Drive could not retrieve the member photo.") from exc
        except Exception as exc:
            clear_google_drive_cache(self.owner_id)
            logger.exception("Google Drive member photo download failed")
            raise GoogleDriveStorageError("Google Drive could not retrieve the member photo.") from exc

    def delete(self, file_id: str) -> None:
        from googleapiclient.errors import HttpError

        drive, _ = self._service()
        try:
            drive.files().delete(fileId=file_id).execute()
        except HttpError as exc:
            status_code = getattr(exc, "status_code", None) or getattr(getattr(exc, "resp", None), "status", None)
            if status_code == 404:
                return
            clear_google_drive_cache(self.owner_id)
            logger.exception("Google Drive member photo deletion failed")
            raise GoogleDriveStorageError("Google Drive could not delete the member photo.") from exc
        except Exception as exc:
            clear_google_drive_cache(self.owner_id)
            logger.exception("Google Drive member photo deletion failed")
            raise GoogleDriveStorageError("Google Drive could not delete the member photo.") from exc
