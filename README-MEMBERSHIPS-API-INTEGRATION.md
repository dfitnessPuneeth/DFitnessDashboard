# GymDashboard — Memberships API + Frontend Integration

This patch connects the existing Memberships UI to the FastAPI/PostgreSQL backend. It reuses the existing `memberships` table and does **not** add or alter database columns, so no Alembic migration is required.

## Included files

### Backend

- `backend/app/api/router.py` — registers Health, Members, Plans, and Memberships routers.
- `backend/app/api/v1/memberships.py` — REST endpoints.
- `backend/app/schemas/membership.py` — Pydantic request/response models.
- `backend/app/services/membership_service.py` — business rules, persistence, and audit logging.
- `backend/tests/test_membership_schemas.py` — schema and inclusive-date calculation tests.

### Frontend

- `frontend-dfitness/src/pages/memberships/memberships-api.ts` — API mapping and requests.
- `frontend-dfitness/src/pages/memberships/memberships-context.tsx` — API-backed provider and member-profile summary synchronization.
- `frontend-dfitness/src/pages/memberships/memberships-page.tsx` — existing UI retained, with async create/cancel and loading/error handling.

## Installation

1. Stop the frontend and backend development servers.
2. Extract the ZIP into the project root, for example `D:\DFitness\DFitnessDashboard`.
3. Allow the included files to be overwritten.
4. Do not overwrite `.env` files.
5. No package changes or database migration are required.

The existing project should already have the Members and Plans API integrations installed, because the Memberships UI consumes those providers.

## Run backend tests

From `backend`, with the virtual environment activated:

```powershell
python -m pytest tests/test_membership_schemas.py -q
```

The patch's membership test file contains 8 tests, including inclusive end-date calculations and month-end/leap-year clamping.

## Start both applications

Backend:

```powershell
cd D:\DFitness\DFitnessDashboard\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Frontend (new terminal):

```powershell
cd D:\DFitness\DFitnessDashboard\frontend-dfitness
npm run build
npm run dev
```

Open `http://127.0.0.1:8000/docs` to see the Memberships endpoints.

## Endpoints

- `POST /api/v1/memberships` — create a pending membership from an active plan.
- `GET /api/v1/memberships` — list, search, filter by member/status, and paginate.
- `GET /api/v1/memberships/{membership_id}` — retrieve a membership.
- `POST /api/v1/memberships/{membership_id}/cancel` — cancel with an optional reason.

Example create body:

```json
{
  "member_id": "<member UUID>",
  "plan_id": "<plan UUID>",
  "start_date": "2027-01-01",
  "overlap_acknowledged": false,
  "notes": "New annual membership"
}
```

## Business rules

- Only existing, non-archived members can receive memberships.
- Only active plans can be used for new memberships.
- Plan name, duration, and price are copied into the membership at creation; later plan edits do not change existing memberships.
- Membership start date must be today or a future date in `Asia/Kolkata`.
- End date is inclusive. Month/year durations clamp to the final valid day of the target month, then subtract one day.
- Overlapping non-cancelled memberships require `overlap_acknowledged=true`. The API re-checks overlap under a row lock on the member to reduce concurrent duplicate creation.
- New memberships always begin as `pending_payment`. This API deliberately does not offer a client-callable `mark-paid` endpoint; payment confirmation must be performed by the Payments backend after trusted payment verification.
- The database column is named `memberships.price`; the API and frontend treat its integer value as paise, matching the project-wide money convention.
- Membership changes write `audit_logs` with `owner_id=NULL` until Firebase owner authentication is integrated.

## Payment/cancellation limitations

Cancellation changes the membership status to `cancelled`, sets `cancelled_at`, and clears the membership's `paid_at` to satisfy the existing database check constraint (`paid_at` is populated only while status is `paid`). Any payment record remains separately stored in the `payments` table. This endpoint does not initiate refunds or revoke an external payment link; those workflows must be handled by the Payments integration.

The existing Payments frontend still uses its demo context. Its `markMembershipPaid` method is temporarily retained as a **local-only bridge** so the current Payments UI does not break. That local status change is not persisted; the later Payments API integration must replace it with server-side verified payment processing.

Authentication is not yet enforced. Keep the API restricted to local development until Firebase token verification and owner authorization are implemented.
