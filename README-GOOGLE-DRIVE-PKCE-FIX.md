# Google Drive OAuth PKCE callback fix

## Root cause

The authorization URL included `code_challenge_method=S256`, so `google-auth-oauthlib` generated a PKCE `code_verifier` when `/integrations/google-drive/connect` created its `Flow`. The callback created a completely new `Flow` without that original verifier. Google therefore could not complete the authorization-code exchange (typically an `invalid_grant` / missing or mismatched code verifier error). The callback hid the underlying exception behind a generic UI message.

## Changes

- Persist the PKCE verifier encrypted in `owner_google_drive_integrations.oauth_code_verifier_encrypted`.
- Restore that exact verifier in the callback with `autogenerate_code_verifier=False`.
- Consume and clear the one-time verifier and state before token exchange to prevent callback replay.
- Add Alembic revision `20261229_03` after `20261229_02`.
- Add a regression test proving the verifier survives encryption/decryption and is reused by the callback Flow.

## Apply

Extract this patch over the project root and allow the included files to overwrite their counterparts. Then, from `backend` with the project virtual environment active:

```powershell
python -m pip install -r requirements.txt
alembic current
alembic upgrade head
python -m pytest tests/test_google_drive_tokens.py -q
```

Expected Alembic head: `20261229_03`.

Restart FastAPI and start a NEW Google Drive connection from Settings. Do not reuse an old authorization tab or callback URL; its OAuth state was created before the PKCE fix.

The migration is additive and nullable. Existing owner rows and stored Google Drive connection data are preserved.


## Follow-up scope compatibility fix

The follow-up archive `gym-google-drive-scope-fix.zip` updates the OAuth request to use Google's canonical `https://www.googleapis.com/auth/userinfo.email` scope instead of the shorthand `email` alias. This aligns the requested scope with the scope reported by Google's token endpoint. It also removes `include_granted_scopes=true`, because this app does not use incremental authorization and should not merge unrelated previously granted scopes into this narrow Drive connection. The callback still verifies the signed Google ID token, matches the verified email to the registered gym owner, and creates the app's private Drive folder using the returned credentials. No database migration is required.
