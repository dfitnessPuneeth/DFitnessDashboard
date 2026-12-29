# Overview live PostgreSQL data integration

This patch replaces the Overview page's hardcoded demo metrics, revenue values, membership-health values, upcoming expirations, and recent-member rows with data returned by FastAPI.

## Endpoint

- `GET /api/v1/overview/summary`
- Protected by the existing Firebase `get_current_owner` dependency through `backend/app/api/router.py`.
- Reads the existing `members`, `member_workout_goals`, `memberships`, and `payments` tables.
- No database migration or new table is required.

## Data definitions

- Total members: non-archived member profiles.
- Active memberships: paid memberships whose start and end dates include today's Asia/Kolkata date.
- Monthly collections: successful payments whose `paid_at` calendar date falls in the current Asia/Kolkata month.
- Expiring in 7 days: paid memberships with an end date from today through seven days from today, inclusive.
- Revenue chart: six calendar months including the current month, grouped by the Asia/Kolkata calendar date of successful payment `paid_at` values.
- Upcoming expirations: up to four paid memberships due to expire within seven days.
- Recent members: up to four non-archived profiles ordered by `created_at` descending.
- Membership-health categories are mutually exclusive: active, pending payment, and other (upcoming, expired, or cancelled). Expiring memberships are a subset of active memberships and are shown in the separate expiry KPI/list.

All money values are read from the existing paise columns and converted to INR only for display. The frontend uses the authenticated `apiRequest` helper, which attaches the current Firebase ID token.

## Install

Extract this ZIP at:

`D:\DFitness\DFitnessDashboard`

Merge folders and overwrite only the listed source files. The backend router file is updated to include the protected Overview router; it preserves the authentication, health, members, plans, memberships, payments, settings, reminders, notifications, reports, and activity routers.

## Verification

Backend:

```powershell
cd backend
python -m pytest tests/test_overview.py -q
uvicorn app.main:app --reload
```

Frontend:

```powershell
cd frontend-dfitness
npm run build
npm run dev
```

Open the Overview page while signed in. Its header should say `Live database data`; use the Refresh button after adding a member, membership, or payment.

No migrations are required.
