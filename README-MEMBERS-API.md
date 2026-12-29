# GymDashboard Members API

This patch adds the first database-backed business API module without changing the frontend.

## Included

- `POST /api/v1/members` — create a member.
- `GET /api/v1/members` — search and paginate members.
- `GET /api/v1/members/{member_id}` — retrieve one member.
- `PATCH /api/v1/members/{member_id}` — partially update a member.
- `POST /api/v1/members/{member_id}/archive` — archive a member (soft archive).
- `POST /api/v1/members/{member_id}/restore` — restore an archived member.
- Normalized `member_workout_goals` relationship and `goals` array in API responses.
- Audit log entries for create, update, archive, and restore. Health notes and emergency-contact details are deliberately excluded from audit snapshots.
- Pydantic validation for Indian mobile numbers, email, date of birth, body measurements, workout-goal uniqueness, health consent, and WhatsApp opt-in timestamps.

## Installation

Extract the patch into the project root (`D:\DFitness\DFitnessDashboard`) and allow the listed files to be overwritten. Do not overwrite `.env`.

From `backend` with the virtual environment active:

```powershell
python -m pip install -r requirements.txt
```

For running the schema tests:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_member_schemas.py -q
```

Start the API:

```powershell
uvicorn app.main:app --reload
```

Swagger: `http://127.0.0.1:8000/docs`

## API contract

The API uses snake_case JSON fields to match the database. The frontend currently uses camelCase TypeScript models; map between the two in a frontend API adapter when we integrate it. `health_consent` is a write-only boolean input. The database stores the timestamp as `health_consent_at`. A successful opt-in sets `whatsapp_opt_in_at` server-side; opting out clears it.

List query parameters:

- `search` — matches full name, phone, or email.
- `archive_status=active|archived|all` — defaults to `active`.
- `page` — defaults to 1.
- `page_size` — defaults to 20, maximum 100.

Permanent DELETE is intentionally not provided because the DB design specifies that members are archived, never deleted.

## Important security boundary

These endpoints currently have no authentication dependency because Firebase owner authentication has not been integrated yet. Run locally only. Do not expose the API to the public internet or deploy it until Firebase token verification and owner authorization are implemented. Audit rows currently use `owner_id = NULL`; the Firebase auth milestone will populate the authenticated owner.

## Database notes

No new database tables or columns are introduced. The ORM relationship maps the existing `members` and `member_workout_goals` tables created by the initial migration.
