# GymDashboard — WhatsApp Reminders & Notifications API Integration

This patch connects the existing React Reminders and Notifications screens to the current FastAPI + SQLAlchemy + PostgreSQL backend.

## Included

### Backend

- `GET /api/v1/reminders` — list persisted reminder records with pagination, optional status filter and search.
- `GET /api/v1/reminders/{id}` — retrieve one reminder.
- `POST /api/v1/reminders/sync` — idempotently create missing reminder rows for existing paid memberships that have not expired. The frontend calls this when opening the Reminders page, so existing paid memberships are backfilled without a manual SQL script.
- `PATCH /api/v1/reminders/{id}/reschedule` — reschedule a queued or failed reminder.
- `POST /api/v1/reminders/{id}/skip` — skip a queued or failed reminder with a reason.
- `POST /api/v1/reminders/{id}/queue` — re-queue an eligible failed or skipped reminder.
- `GET /api/v1/notifications` — list persisted owner notifications, with unread/type filters and pagination.
- `PATCH /api/v1/notifications/{id}/read` — mark one notification as read.
- `POST /api/v1/notifications/read-all` — mark all unread notifications as read.

The API router is updated with the complete route registry for Health, Members, Plans, Memberships, Payments, Settings, Reminders and Notifications. This prevents a partial router overwrite from accidentally hiding previously integrated modules.

### Workflow integration

- When an offline payment succeeds, the payment transaction also creates the single expiry reminder record for that paid membership, using `gym_settings.reminder_days_before` (fallback: 2 days if the settings row has not yet been initialized).
- A member who is archived or has not opted in to WhatsApp is assigned a `skipped` reminder with a reason; no message is sent.
- Cancelling a membership changes an unsent queued/failed reminder to `skipped`.
- Creating/backfilling reminders and rescheduling/skipping/re-queuing are written to `audit_logs`.
- Payment-success notifications continue to be created transactionally by the Payments service and are now read from PostgreSQL by the Notifications screen.

## Important provider limitation

This patch does **not** send WhatsApp messages. There is no WhatsApp provider, approved template configuration, scheduler/worker or signed webhook handler in this milestone. The old browser-only "simulate send", "simulate delivery", "simulate failure" and "mark read" actions are removed. `sent`, `delivered`, `read` and provider-reported `failed` states must only be written after real provider responses/webhooks are integrated.

The `reminder_failed` notification type is available in the database schema, but no new reminder-failure notifications will appear until a real provider integration reports a failure and the webhook workflow is added. Likewise, online payment provider events remain separate future work.

## Install

1. Stop the Vite and Uvicorn development servers.
2. Extract the ZIP into the project root, for example:
   `D:\DFitness\DFitnessDashboard`
3. Allow included files to overwrite existing files.
4. Do not overwrite either `.env` file.
5. No new Python or npm dependencies are required.
6. No Alembic migration is required; the patch uses the existing `whatsapp_reminders`, `owner_notifications`, `memberships`, `members`, `gym_settings` and `audit_logs` tables.

## Run and verify

Backend (from `backend`, with `.venv` activated):

```powershell
python -m pytest tests/test_reminder_notification_schemas.py -q
uvicorn app.main:app --reload
```

Frontend (from `frontend-dfitness`):

```powershell
npm run build
npm run dev
```

Open `/reminders` and `/notifications` in the dashboard. Opening either page triggers a fresh API load. Opening `/reminders` first runs the idempotent reminder sync to backfill paid memberships created before this integration.

## Security and deployment notes

Firebase authentication and owner-level authorization have not yet been integrated. Keep this API restricted to local development. Before deployment, protect every read/write endpoint and add a provider-verified webhook plus a scheduler/worker for actual WhatsApp delivery.
