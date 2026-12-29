# GymDashboard Reports API Integration

This patch moves the Reports screen from browser-context calculations to persisted PostgreSQL aggregates.

## Backend

- `GET /api/v1/reports/summary?range=7d|30d|90d|12m`
- Aggregates successful revenue by the local `paid_at` calendar date.
- Counts payment activity by local `created_at` calendar date.
- Counts new members using local `members.created_at` dates.
- Uses `Asia/Kolkata` for all report calendar boundaries and date grouping.
- Returns a current membership snapshot, expiring memberships, method totals, top plans, recent payments and all period payment rows for CSV export.
- Does not add or modify database tables; no Alembic migration is required.

## Frontend

- Adds `src/pages/reports/reports-api.ts`.
- Updates `src/pages/reports/reports-page.tsx` to fetch the selected range from FastAPI.
- Preserves the existing visual layout, charts, filters/range controls and CSV export.
- Removes dependency on in-memory Members, Memberships and Payments contexts for report calculations.

## Install

Extract the patch at the project root (`D:\DFitness\DFitnessDashboard`) and allow the included files to be overwritten. Do not overwrite `.env` files.

Backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests/test_reports.py -q
uvicorn app.main:app --reload
```

Frontend:

```powershell
cd frontend-dfitness
npm run build
npm run dev
```

Open `GET /docs` and find `GET /api/v1/reports/summary`.

## Notes

- Revenue is recognized from successful payments by `paid_at`, not payment-record creation time.
- Payment activity and success-rate denominator use payment `created_at` within the selected period, matching the existing Reports UI semantics.
- The API currently returns the full list of payment rows created during the selected period to support complete CSV export. For a very high-volume gym, replace this with a streaming CSV endpoint or paginated export.
- This is a reporting read endpoint. It does not expose owner-specific filtering yet; Firebase authentication and tenant/owner scoping remain a separate security milestone.
