# Activity Log API + Frontend Integration

This patch connects the existing Activity Log screen to persisted `audit_logs` records.

## Backend

- `GET /api/v1/activity`
- Optional filters: `entity_type` (`member`, `plan`, `membership`, `payment`, `reminder`), `action` (`created`, `updated`, `deleted`), `from_date`, `to_date` (gym calendar dates, Asia/Kolkata).
- Pagination: `page` (default 1) and `page_size` (default 50, maximum 100).
- Results are newest-first and include a total count and page count.
- `whatsapp_reminder` audit rows are normalized to the UI's `reminder` entity.
- Business-specific actions such as `cancelled`, `archived`, `restored`, `rescheduled`, `skipped`, and `payment_succeeded` are grouped under `updated`, while their summary retains the actual event description.
- Sensitive contact fields, addresses, free-text notes, and provider diagnostics are excluded from returned old/new values.

## Install

1. Stop the backend and frontend dev servers.
2. Extract this ZIP at `D:\DFitness\DFitnessDashboard`, preserving the `backend` and `frontend-dfitness` folders. Allow files to be overwritten.
3. No database migration is required; the existing `audit_logs` table is used.
4. In `backend`, run:
   `python -m pytest tests/test_activity_service.py -q`
5. Start the backend:
   `uvicorn app.main:app --reload`
6. Start the frontend and open **Activity Log**.

## Verify

- `GET http://127.0.0.1:8000/api/v1/activity?page=1&page_size=50` returns a paginated response.
- Try `?entity_type=payment`, `?action=created`, and `?from_date=2026-12-01&to_date=2026-12-31` in `/docs`.
- The Activity Log shows persisted audit rows, newest first, with a Load more control when additional pages exist.
- Export CSV exports the currently loaded and filtered records.
- Confirm a new member/plan/membership/payment/reminder operation appears only if that operation already writes an `audit_logs` row.

## Scope notes

This is a read-only audit-log endpoint. It does not create missing audit events retroactively. Existing member and plan operations will appear only if their backend service writes audit rows. Authentication/owner scoping is not yet enabled; keep this app local-only until Firebase owner authentication is integrated. `owner_id` is currently null in existing service audit writes, so this endpoint must not be exposed publicly or to multiple gym tenants yet.
