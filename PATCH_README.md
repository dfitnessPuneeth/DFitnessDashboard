# DFitness Neon / Alembic connection patch

This patch keeps the local development database configuration intact while
adding the connection behavior needed for Neon:

- `DATABASE_URL` remains the application runtime URL. For Neon, use the
  **pooled** endpoint here.
- `MIGRATION_DATABASE_URL` is an optional Alembic-only override. For Neon, use
  the **direct / unpooled** endpoint here.
- Both connections use pg8000 with certificate-verified TLS for remote hosts.
  Localhost connections do not force TLS.
- Neon URL query parameters are removed after parsing because this project
  supplies TLS through pg8000's `ssl_context` argument.

## Apply the patch

Extract the ZIP into the existing repository root and allow these files to be
added/replaced:

- `backend/app/core/config.py`
- `backend/app/db/connection.py` (new)
- `backend/app/db/session.py`
- `backend/alembic/env.py`
- `backend/.env.example`

Do not replace your real `backend/.env` with `.env.example`. Your current local
`.env` and local `DATABASE_URL` remain unchanged. This patch does not run any
migrations and does not modify a database by itself.

## Use the direct Neon URL for the migration

From PowerShell, in the `backend` directory with the virtual environment active,
run the following. The connection string is entered as a hidden secure prompt,
not written directly into command history:

```powershell
$secure = Read-Host "Paste Neon DIRECT connection string" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $env:MIGRATION_DATABASE_URL = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    alembic upgrade head
}
finally {
    Remove-Item Env:MIGRATION_DATABASE_URL -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    $secure.Dispose()
}
```

The Alembic override is process-local and is removed even if Alembic fails.
The normal `DATABASE_URL` from `.env` is not changed. The migration command will
create the application's tables and enum types on the database named by the
direct Neon URL. Do not run this until you have verified that the entered URL
is the Neon `neondb` production branch's direct endpoint.

After a successful run, verify with the same secure-prompt block but replace
`alembic upgrade head` with `alembic current`. Expected head:
`20261229_03`.

## Notes

The patch uses the already-installed `pg8000` dependency; no new package is
required. SQLAlchemy documents pg8000 TLS through `connect_args` and an
`SSLContext`: https://docs.sqlalchemy.org/en/20/dialects/postgresql.html
