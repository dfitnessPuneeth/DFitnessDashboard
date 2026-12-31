from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


class FirebaseConfigurationError(RuntimeError):
    pass


def _parse_service_account_json(raw_json: str) -> dict[str, Any]:
    """Parse and minimally validate a service-account JSON secret.

    The input is never included in exception messages or logs because it
    contains a private key.
    """
    try:
        service_account_info = json.loads(raw_json)
    except (json.JSONDecodeError, TypeError) as exc:
        raise FirebaseConfigurationError(
            "FIREBASE_SERVICE_ACCOUNT_JSON must contain valid JSON"
        ) from exc

    if not isinstance(service_account_info, dict):
        raise FirebaseConfigurationError(
            "FIREBASE_SERVICE_ACCOUNT_JSON must contain a JSON object"
        )

    required_fields = ("type", "project_id", "client_email", "private_key")
    missing_fields = [
        field for field in required_fields
        if not isinstance(service_account_info.get(field), str)
        or not service_account_info[field].strip()
    ]
    if missing_fields:
        raise FirebaseConfigurationError(
            "FIREBASE_SERVICE_ACCOUNT_JSON is missing required service-account fields: "
            + ", ".join(missing_fields)
        )

    if service_account_info["type"] != "service_account":
        raise FirebaseConfigurationError(
            "FIREBASE_SERVICE_ACCOUNT_JSON must be a service-account credential"
        )

    return service_account_info


def _firebase_app():
    try:
        import firebase_admin
        from firebase_admin import credentials
    except ImportError as exc:
        raise FirebaseConfigurationError("Install backend requirements to enable Firebase Authentication") from exc

    try:
        return firebase_admin.get_app()
    except ValueError:
        pass

    project_id = settings.firebase_project_id
    if not project_id:
        raise FirebaseConfigurationError("FIREBASE_PROJECT_ID is not configured")

    service_account_json = settings.firebase_service_account_json
    service_account_path = settings.firebase_service_account_path

    if service_account_json and service_account_json.strip():
        service_account_info = _parse_service_account_json(service_account_json)
        credential_project_id = service_account_info["project_id"]
        if credential_project_id != project_id:
            raise FirebaseConfigurationError(
                "FIREBASE_SERVICE_ACCOUNT_JSON belongs to a different Firebase project "
                "than FIREBASE_PROJECT_ID"
            )
        try:
            credential = credentials.Certificate(service_account_info)
        except Exception as exc:
            raise FirebaseConfigurationError("Firebase service-account JSON is invalid") from exc
    elif service_account_path:
        path = Path(service_account_path).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.is_file():
            raise FirebaseConfigurationError(
                f"Firebase service-account file was not found: {path}"
            )
        try:
            credential = credentials.Certificate(str(path))
        except Exception as exc:
            raise FirebaseConfigurationError("Firebase service-account JSON is invalid") from exc
    else:
        # Application Default Credentials are appropriate for hosted Google
        # environments. For local Windows development, configure the service
        # account path in backend/.env instead.
        credential = credentials.ApplicationDefault()

    try:
        return firebase_admin.initialize_app(
            credential,
            options={"projectId": project_id},
        )
    except Exception as exc:
        raise FirebaseConfigurationError("Firebase Admin could not be initialized") from exc


def _decode_firebase_token(id_token: str) -> dict[str, Any]:
    from firebase_admin import auth as firebase_auth

    app = _firebase_app()
    return firebase_auth.verify_id_token(
        id_token,
        app=app,
        check_revoked=settings.firebase_check_revoked,
    )


def get_firebase_identity(
    credentials_header: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    if credentials_header is None or credentials_header.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A Firebase ID token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = _decode_firebase_token(credentials_header.credentials)
    except FirebaseConfigurationError as exc:
        logger.error("Firebase authentication is not configured: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase Authentication is not configured on the API.",
        ) from exc
    except Exception as exc:
        error_name = type(exc).__name__
        if error_name in {
            "InvalidIdTokenError",
            "ExpiredIdTokenError",
            "RevokedIdTokenError",
            "UserDisabledError",
            "UserNotFoundError",
            "InvalidArgumentError",
            "TenantIdMismatchError",
            "ValueError",
        }:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="The Firebase ID token is invalid or expired. Sign in again.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        logger.exception("Firebase token verification failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase token verification is temporarily unavailable.",
        ) from exc

    uid = claims.get("uid") or claims.get("sub")
    email = claims.get("email")
    if not isinstance(uid, str) or not uid.strip():
        raise HTTPException(status_code=401, detail="The Firebase token has no user ID.")
    if not isinstance(email, str) or not email.strip():
        raise HTTPException(status_code=403, detail="A verified email address is required.")
    if claims.get("email_verified") is not True:
        raise HTTPException(status_code=403, detail="Verify your email address before continuing.")

    return claims
