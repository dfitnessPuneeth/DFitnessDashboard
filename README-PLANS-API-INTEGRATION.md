# GymDashboard — Plans & Pricing API Integration

This patch connects the existing Plans & Pricing screen to the FastAPI backend and PostgreSQL `plans` table. It preserves the existing page layout and local search/filter/sort behavior.

## Included changes

### Backend
- `backend/app/schemas/plan.py`: Pydantic create, patch, read, and paginated-list schemas.
- `backend/app/services/plan_service.py`: list/search, create, read, update, uniqueness handling, and audit logging.
- `backend/app/api/v1/plans.py`: REST endpoints.
- `backend/app/api/router.py`: registers the plans router.
- `backend/tests/test_plan_schemas.py`: plan schema validation tests.
- `backend/scripts/seed_demo_plans.py`: optional, idempotent seed of the six old UI demo plans.

### Frontend
- `frontend-dfitness/src/pages/plans/plans-api.ts`: API requests and snake_case/camelCase mapping.
- `frontend-dfitness/src/pages/plans/plans-context.tsx`: API-backed plan state, loading/error handling, create/update/activate/deactivate.
- `frontend-dfitness/src/pages/plans/plans-page.tsx`: preserves the existing screen while handling API loading, duplicate/server validation errors, and asynchronous saves. Existing price text encoding artifacts in this page are corrected as well.

## Database migration

No migration is required. This module uses the existing `plans` table and `duration_unit` PostgreSQL enum from the initial migration. It does not add or modify database columns.

Plan prices are sent and stored as integer paise (`price_paise`). The UI continues to accept INR and converts to paise before sending the request.

## Install

1. Stop the frontend Vite server and backend Uvicorn server.
2. Extract the ZIP into the project root, for example `D:\DFitness\DFitnessDashboard`, allowing the included files to be overwritten.
3. Do not overwrite `.env` files.
4. Ensure the frontend already has `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1` from the Members integration.
5. Backend dependencies are unchanged. With the backend virtual environment active, run:

   ```powershell
   python -m pytest tests/test_plan_schemas.py -q
   uvicorn app.main:app --reload
   ```

6. In a second terminal, restart the frontend:

   ```powershell
   cd frontend-dfitness
   npm run build
   npm run dev
   ```

## Endpoints

- `GET /api/v1/plans?search=&is_active=&page=1&page_size=100`
- `POST /api/v1/plans`
- `GET /api/v1/plans/{plan_id}`
- `PATCH /api/v1/plans/{plan_id}`

The existing UI loads all pages from the list endpoint, then applies its current client-side search, status filter, and sort options.

## Optional: restore the six demo catalog entries

The original six plans existed only in frontend mock data, so they are not automatically inserted into PostgreSQL. The Plans screen will initially show an empty catalog if the `plans` table is empty. You can create plans through the UI, or choose to restore those six demonstration records by running this opt-in command from the backend directory:

```powershell
python scripts/seed_demo_plans.py
```

The seed script is idempotent by case-insensitive plan name and never overwrites an existing plan. It is not run automatically.

## Verification checklist

1. Open `/docs` and confirm the four Plans endpoints appear.
2. Open Plans & Pricing; records should load from the API.
3. Create a plan and refresh the browser; it should persist.
4. Edit the plan's name, duration, description, price, and active flag; changes should persist.
5. Deactivate and reactivate a plan; the status should persist after refresh.
6. Try a duplicate name with different letter casing; the API should return HTTP 409 and the dialog should display the message.
7. Confirm the displayed INR amount corresponds to the integer `price_paise` stored in PostgreSQL.

## Notes

- Authentication/owner authorization is not yet implemented; keep the backend local during development.
- Audit rows currently use `owner_id = NULL`, matching the current Members API integration until Firebase owner authentication is added.
- Memberships already copy plan name, duration, and price into a snapshot. Updating or deactivating a plan does not rewrite existing membership snapshots.
- This patch does not connect Memberships or Payments to their backend APIs.
