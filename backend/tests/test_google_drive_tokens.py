from cryptography.fernet import Fernet
from google_auth_oauthlib.flow import Flow
from urllib.parse import urlparse, parse_qs
import hashlib
import base64

from app.core.config import settings
from app.storage.google_drive import decrypt_refresh_token, encrypt_refresh_token


def test_google_drive_refresh_token_is_encrypted_and_round_trips(monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    monkeypatch.setattr(settings, "google_drive_token_encryption_key", key)

    original = "test-refresh-token-value-not-a-real-credential"
    encrypted = encrypt_refresh_token(original)

    assert encrypted != original
    assert decrypt_refresh_token(encrypted) == original


def test_encrypted_token_does_not_contain_plaintext(monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    monkeypatch.setattr(settings, "google_drive_token_encryption_key", key)

    original = "another-test-token"
    encrypted = encrypt_refresh_token(original)

    assert original not in encrypted


def test_pkce_verifier_can_be_restored_for_oauth_callback(monkeypatch):
    key = Fernet.generate_key().decode("ascii")
    monkeypatch.setattr(settings, "google_drive_token_encryption_key", key)
    client_config = {
        "web": {
            "client_id": "test-client.apps.googleusercontent.com",
            "client_secret": "test-secret",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://127.0.0.1:8000/callback"],
        }
    }
    first_flow = Flow.from_client_config(
        client_config,
        scopes=["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/drive.file"],
        state="test-state",
        redirect_uri="http://127.0.0.1:8000/callback",
    )
    auth_url, _ = first_flow.authorization_url(access_type="offline")
    assert first_flow.code_verifier
    query = parse_qs(urlparse(auth_url).query)
    assert query.get("code_challenge_method") == ["S256"]

    encrypted_verifier = encrypt_refresh_token(first_flow.code_verifier)
    restored_verifier = decrypt_refresh_token(encrypted_verifier)
    callback_flow = Flow.from_client_config(
        client_config,
        scopes=["openid", "https://www.googleapis.com/auth/userinfo.email", "https://www.googleapis.com/auth/drive.file"],
        state="test-state",
        redirect_uri="http://127.0.0.1:8000/callback",
        code_verifier=restored_verifier,
        autogenerate_code_verifier=False,
    )
    assert callback_flow.code_verifier == first_flow.code_verifier


def test_google_drive_oauth_requests_canonical_google_email_scope():
    from app.api.v1.google_drive import GOOGLE_EMAIL_SCOPE, OAUTH_SCOPES

    assert GOOGLE_EMAIL_SCOPE == "https://www.googleapis.com/auth/userinfo.email"
    assert "email" not in OAUTH_SCOPES
    assert GOOGLE_EMAIL_SCOPE in OAUTH_SCOPES
    assert "https://www.googleapis.com/auth/drive.file" in OAUTH_SCOPES


def test_authorization_url_uses_canonical_scope_and_pkce():
    from urllib.parse import parse_qs, urlparse

    client_config = {
        "web": {
            "client_id": "test-client.apps.googleusercontent.com",
            "client_secret": "test-secret",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://127.0.0.1:8000/callback"],
        }
    }
    from app.api.v1.google_drive import OAUTH_SCOPES
    flow = Flow.from_client_config(
        client_config,
        scopes=OAUTH_SCOPES,
        state="scope-test",
        redirect_uri="http://127.0.0.1:8000/callback",
    )
    auth_url, _ = flow.authorization_url(access_type="offline", prompt="consent select_account")
    params = parse_qs(urlparse(auth_url).query)
    requested = set(params["scope"][0].split())

    assert requested == set(OAUTH_SCOPES)
    assert "email" not in requested
    assert "https://www.googleapis.com/auth/userinfo.email" in requested
    assert "https://www.googleapis.com/auth/drive.file" in requested
    assert params.get("code_challenge_method") == ["S256"]
