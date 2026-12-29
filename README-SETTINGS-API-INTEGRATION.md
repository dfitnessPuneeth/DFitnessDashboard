# GymDashboard Settings API + Frontend Integration

This patch connects the existing Gym Settings screen to the existing PostgreSQL `gym_settings` singleton table. It does not add or alter database tables, columns, enums, or Alembic revisions.

## Included

### Backend
- `GET /api/v1/settings` reads the singleton settings record.
- If the row with `id = 1` does not exist, GET initializes it with the schema defaults (`Your Gym`, `Asia/Kolkata`, `INR`, and 2 reminder days).
- `PATCH /api/v1/settings` updates only editable fields: `name`, `address`, `phone`, `email`, and `reminder_days_before`.
- The API validates gym name, email format, and reminder timing (0–30 days).
- Timezone and currency stay fixed to `Asia/Kolkata` and `INR` for this release.

### Frontend
- Existing Settings UI is retained.
- Saved settings load from the API and persist across refreshes.
- Save is asynchronous and reports API validation/connectivity errors.
- The page no longer describes settings as session-only demo data.
- The settings provider exposes loading and load-error state for dependent modules such as reminders.

## Install
1. Stop the frontend and backend development servers.
2. Extract the ZIP into the project root: `D:\DFitness\DFitnessDashboard`.
3. Allow included files to be overwritten. Do not overwrite `.env`.
4. From `backend`, with the virtual environment active, run:

   ```powershell
   python -m pytest tests/test_gym_settings_schemas.py -q
   uvicorn app.main:app --reload
   ```

5. From `frontend-dfitness`, run:

   ```powershell
   npm run build
   npm run dev
   ```

## Verify
- Open `GET /api/v1/settings` in Swagger; the endpoint should return the singleton settings row.
- Update the gym name and reminder timing in the Settings screen.
- Save, refresh the browser, and confirm values remain.
- Try reminder timing below 0 or above 30; the API should reject it.
- Confirm timezone and currency remain read-only and return `Asia/Kolkata` / `INR`.

## Notes
- No migration is required because `gym_settings` already exists in the initial schema.
- Settings changes are not written to `audit_logs`: the current schema's `audit_logs.entity_id` is UUID while the singleton `gym_settings.id` is a smallint. The schema would need an explicit design change to audit this row without inventing a surrogate identifier.
- Firebase authentication and owner authorization are still not connected. Keep the API local-only until authentication is implemented.
- This patch doesn't send WhatsApp messages or create reminder jobs. It persists the timing configuration used by the subsequent Reminders API integration.
