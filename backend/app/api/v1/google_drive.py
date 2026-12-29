from __future__ import annotations

import hashlib
import html
import json
import logging
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import HTMLResponse
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.google_drive import OwnerGoogleDriveIntegration
from app.models.gym import Owner
from app.security.dependencies import get_current_owner
from app.storage.google_drive import (
    DRIVE_FILE_SCOPE,
    GoogleDriveConfigurationError,
    encrypt_refresh_token,
    decrypt_refresh_token,
    clear_google_drive_cache,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/integrations/google-drive", tags=["Google Drive integration"])
GOOGLE_EMAIL_SCOPE = "https://www.googleapis.com/auth/userinfo.email"
OAUTH_SCOPES = ["openid", GOOGLE_EMAIL_SCOPE, DRIVE_FILE_SCOPE]
STATE_TTL = timedelta(minutes=10)


def _client_config() -> dict:
    if not settings.google_drive_client_id or not settings.google_drive_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Drive OAuth is not configured. Add the Google client ID and secret to backend/.env.",
        )
    return {
        "web": {
            "client_id": settings.google_drive_client_id,
            "client_secret": settings.google_drive_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [settings.google_drive_redirect_uri],
        }
    }


def _callback_page(result: str, message: str) -> HTMLResponse:
    """Return a small popup page that notifies the opener without exposing tokens."""
    frontend_origin = settings.google_drive_frontend_origin.rstrip("/")
    parsed = urlparse(frontend_origin)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        frontend_origin = "http://localhost:5173"
    payload = json.dumps(
        {"type": "dfitness-google-drive-oauth", "status": result, "message": message}
    ).replace("</", "<\\/")
    target_origin = json.dumps(frontend_origin)
    safe_message = html.escape(message)
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DFitness Google Drive</title></head><body style="font-family:system-ui,sans-serif;padding:32px;color:#222">
<h2>{'Google Drive connected' if result == 'success' else 'Google Drive connection not completed'}</h2>
<p>{safe_message}</p><p>You can close this window and return to DFitness.</p>
<script>
(function() {{
  const payload = {payload};
  const targetOrigin = {target_origin};
  if (window.opener && !window.opener.closed) {{
    window.opener.postMessage(payload, targetOrigin);
  }}
  window.setTimeout(() => window.close(), 450);
}})();
</script></body></html>"""
    return HTMLResponse(page)


def _create_drive_folder(credentials, existing_folder_id: str | None) -> str:
    drive = build("drive", "v3", credentials=credentials, cache_discovery=False)
    if existing_folder_id:
        try:
            existing = drive.files().get(fileId=existing_folder_id, fields="id,mimeType").execute()
            if existing.get("mimeType") == "application/vnd.google-apps.folder":
                return str(existing_folder_id)
        except HttpError as exc:
            response = getattr(exc, "resp", None)
            if getattr(response, "status", None) != 404:
                raise
    created = drive.files().create(
        body={"name": settings.google_drive_folder_name, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    folder_id = created.get("id")
    if not folder_id:
        raise RuntimeError("Google Drive did not return the photo folder ID.")
    return str(folder_id)


@router.get("/status", summary="Get the gym owner's Google Drive connection status")
def google_drive_status(
    owner: Owner = Depends(get_current_owner),
    db: Session = Depends(get_db),
) -> dict:
    integration = db.get(OwnerGoogleDriveIntegration, owner.id)
    connected = bool(
        integration
        and integration.refresh_token_encrypted
        and integration.folder_id
        and integration.connected_at
    )
    return {
        "connected": connected,
        "account_email": integration.google_email if connected else None,
        "folder_name": settings.google_drive_folder_name if connected else None,
        "connected_at": integration.connected_at if connected else None,
    }


@router.post("/connect", summary="Start Google Drive OAuth connection")
def connect_google_drive(
    owner: Owner = Depends(get_current_owner),
    db: Session = Depends(get_db),
) -> dict:
    _client_config()
    if settings.google_drive_frontend_origin not in settings.cors_origins:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GOOGLE_DRIVE_FRONTEND_ORIGIN must also be included in CORS_ORIGINS.",
        )
    try:
        # Validate the encryption key before sending the owner through OAuth.
        from app.storage.google_drive import _fernet
        _fernet()
    except GoogleDriveConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    raw_state = secrets.token_urlsafe(32)
    state_hash = hashlib.sha256(raw_state.encode("utf-8")).hexdigest()
    integration = db.get(OwnerGoogleDriveIntegration, owner.id)
    if integration is None:
        integration = OwnerGoogleDriveIntegration(owner_id=owner.id)
        db.add(integration)
    integration.oauth_state_hash = state_hash
    integration.oauth_state_expires_at = datetime.now(timezone.utc) + STATE_TTL
    db.commit()

    flow = Flow.from_client_config(
        _client_config(),
        scopes=OAUTH_SCOPES,
        state=raw_state,
        redirect_uri=settings.google_drive_redirect_uri,
    )
    authorization_url, _ = flow.authorization_url(
        access_type="offline",
        prompt="consent select_account",
    )
    # google-auth-oauthlib generates a PKCE verifier when building the
    # authorization URL. The callback uses a new Flow instance, so preserve
    # this verifier encrypted alongside the one-time state.
    if not flow.code_verifier:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth could not initialize PKCE verification. Check the google-auth-oauthlib installation.",
        )
    integration.oauth_code_verifier_encrypted = encrypt_refresh_token(flow.code_verifier)
    db.commit()
    return {"authorization_url": authorization_url}


@router.get("/callback", response_class=HTMLResponse, include_in_schema=False)
def google_drive_oauth_callback(
    state: str | None = Query(default=None),
    code: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    if not state:
        return _callback_page("error", "The Google authorization response did not include a valid state. Start the connection again from DFitness Settings.")

    state_hash = hashlib.sha256(state.encode("utf-8")).hexdigest()
    integration = db.scalar(
        select(OwnerGoogleDriveIntegration).where(
            OwnerGoogleDriveIntegration.oauth_state_hash == state_hash,
            OwnerGoogleDriveIntegration.oauth_state_expires_at > datetime.now(timezone.utc),
        )
    )
    if integration is None:
        return _callback_page("error", "This Google authorization request has expired or was already used. Start again from DFitness Settings.")

    # Read the PKCE verifier and consume state before exchanging the code so
    # this callback cannot be replayed. The verifier is encrypted at rest and
    # deleted as soon as it has been retrieved for this one-time exchange.
    code_verifier_encrypted = integration.oauth_code_verifier_encrypted
    integration.oauth_state_hash = None
    integration.oauth_state_expires_at = None
    integration.oauth_code_verifier_encrypted = None
    db.commit()

    if error:
        return _callback_page("error", "Google Drive access was cancelled or denied. You can try connecting again from Settings.")
    if not code:
        return _callback_page("error", "Google did not return an authorization code. Start the connection again.")

    owner = db.get(Owner, integration.owner_id)
    if owner is None:
        return _callback_page("error", "The DFitness owner account could not be found. Sign in again and retry.")

    try:
        if not code_verifier_encrypted:
            raise RuntimeError(
                "The PKCE code verifier is missing or expired. Start a new Google Drive connection from Settings."
            )
        code_verifier = decrypt_refresh_token(code_verifier_encrypted)
        flow = Flow.from_client_config(
            _client_config(),
            scopes=OAUTH_SCOPES,
            state=state,
            redirect_uri=settings.google_drive_redirect_uri,
            code_verifier=code_verifier,
            autogenerate_code_verifier=False,
        )
        flow.fetch_token(code=code)
        credentials = flow.credentials
        if not credentials.id_token:
            raise RuntimeError("Google did not return an OpenID identity token.")
        claims = id_token.verify_oauth2_token(
            credentials.id_token,
            Request(),
            settings.google_drive_client_id,
        )
        google_email = str(claims.get("email") or "").strip()
        email_verified = claims.get("email_verified") is True
        if not email_verified or google_email.casefold() != owner.email.strip().casefold():
            return _callback_page(
                "error",
                "The Google account you selected does not match the registered DFitness owner email. Select the same Google account used to sign in to DFitness.",
            )

        refresh_token = credentials.refresh_token
        if not refresh_token:
            # Google can omit a refresh token on subsequent grants. Keep the
            # existing encrypted token if this is a reconnect of the same owner.
            if not integration.refresh_token_encrypted:
                raise RuntimeError("Google did not issue an offline refresh token. Reconnect and approve Drive access again.")
            encrypted_refresh_token = integration.refresh_token_encrypted
        else:
            encrypted_refresh_token = encrypt_refresh_token(refresh_token)

        folder_id = _create_drive_folder(credentials, integration.folder_id)
        integration.google_email = google_email
        integration.refresh_token_encrypted = encrypted_refresh_token
        integration.folder_id = folder_id
        integration.connected_at = datetime.now(timezone.utc)
        db.commit()
        clear_google_drive_cache(owner.id)
        logger.info("Google Drive connected for owner_id=%s", owner.id)
        return _callback_page("success", "DFitness is now connected to the gym owner's Google Drive.")
    except HTTPException:
        db.rollback()
        logger.exception("Google Drive OAuth callback configuration failed")
        return _callback_page("error", "Google Drive could not be connected. Check the backend OAuth configuration and retry.")
    except Exception as exc:
        db.rollback()
        logger.exception("Google Drive OAuth callback failed")
        if isinstance(exc, GoogleDriveConfigurationError):
            message = str(exc)
        else:
            message = "Google Drive could not be connected. Check the Google Cloud OAuth setup and try again."
        return _callback_page("error", message)
