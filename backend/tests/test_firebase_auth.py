from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.security import firebase as firebase_security


def bearer(token: str = "sample-token") -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_firebase_identity_requires_bearer_token():
    try:
        firebase_security.get_firebase_identity(None)
        raise AssertionError("Expected missing bearer token to be rejected")
    except HTTPException as exc:
        assert exc.status_code == 401


def test_firebase_identity_returns_verified_claims(monkeypatch):
    expected = {
        "uid": "firebase-user-1",
        "email": "owner@example.com",
        "email_verified": True,
    }
    monkeypatch.setattr(firebase_security, "_decode_firebase_token", lambda _: expected)

    result = firebase_security.get_firebase_identity(bearer())

    assert result == expected


def test_firebase_identity_rejects_unverified_email(monkeypatch):
    monkeypatch.setattr(
        firebase_security,
        "_decode_firebase_token",
        lambda _: {"uid": "firebase-user-1", "email": "owner@example.com", "email_verified": False},
    )

    try:
        firebase_security.get_firebase_identity(bearer())
        raise AssertionError("Expected unverified email to be rejected")
    except HTTPException as exc:
        assert exc.status_code == 403


def test_invalid_firebase_token_returns_401(monkeypatch):
    def reject_token(_: str):
        raise ValueError("invalid token")

    monkeypatch.setattr(firebase_security, "_decode_firebase_token", reject_token)

    try:
        firebase_security.get_firebase_identity(bearer())
        raise AssertionError("Expected invalid token to be rejected")
    except HTTPException as exc:
        assert exc.status_code == 401


def test_current_owner_rejects_database_with_multiple_owner_rows():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from uuid import uuid4

    from fastapi import HTTPException

    from app.security.dependencies import get_current_owner

    db = MagicMock()
    db.scalars.return_value.all.return_value = [
        SimpleNamespace(id=uuid4(), firebase_uid="uid-one"),
        SimpleNamespace(id=uuid4(), firebase_uid="uid-two"),
    ]

    try:
        get_current_owner({"uid": "uid-one"}, db)
        raise AssertionError("Expected multiple owner rows to be rejected")
    except HTTPException as exc:
        assert exc.status_code == 409


def test_current_owner_sets_server_derived_owner_id():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from uuid import uuid4

    from app.security.dependencies import get_current_owner

    owner_id = uuid4()
    owner = SimpleNamespace(id=owner_id, firebase_uid="uid-one")
    db = MagicMock()
    db.info = {}
    db.scalars.return_value.all.return_value = [owner]

    result = get_current_owner({"uid": "uid-one"}, db)

    assert result is owner
    assert db.info["current_owner_id"] == owner_id


def test_deleted_firebase_user_token_returns_401(monkeypatch):
    class UserNotFoundError(Exception):
        pass

    def reject_deleted_user(_: str):
        raise UserNotFoundError("Firebase user no longer exists")

    monkeypatch.setattr(firebase_security, "_decode_firebase_token", reject_deleted_user)

    try:
        firebase_security.get_firebase_identity(bearer())
        raise AssertionError("Expected deleted Firebase user to be rejected")
    except HTTPException as exc:
        assert exc.status_code == 401
