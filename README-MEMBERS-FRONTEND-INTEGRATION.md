# GymDashboard Members Frontend API Integration

This patch connects the existing Members UI to the FastAPI Members endpoints.

## Files

- `src/lib/api.ts`: shared fetch helper and API error handling.
- `src/pages/members/members-api.ts`: API DTOs, snake_case/camelCase mapping, paginated list retrieval.
- `src/pages/members/members-context.tsx`: API-backed provider, preserving `members` and `setMembers` for existing Memberships/Payments contexts.
- `src/pages/members/members-page.tsx`: existing Members UI, updated to use the API-backed context and await form/archive operations.
- `.env.example`: Vite API base URL.

## Apply

Extract the patch into the project root `D:\DFitness\DFitnessDashboard`, allowing the listed files to be overwritten. Do not overwrite your existing frontend `.env`.

If `frontend-dfitness/.env` does not already contain this setting, add:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Restart the Vite dev server after changing `.env`.

Keep the FastAPI server running at `http://127.0.0.1:8000`.

## Verify

From `frontend-dfitness`:

```powershell
npm run build
```

Then test in the UI:

1. Load Members and confirm existing PostgreSQL records appear.
2. Create a member and refresh the browser; the new record should remain.
3. Edit the record and refresh; changes should remain.
4. Archive, select Archived, then restore.
5. Try a duplicate phone number; the API's HTTP 409 message should appear in the form.

## Important transitional behavior

- The list fetches all API pages in batches of 100 and the existing UI performs client-side filtering/sorting/pagination. For a larger gym, we should later move search/filter/pagination fully server-side.
- Membership and payment summaries in the Member profile remain empty until those modules are connected to their backend APIs. Existing Memberships/Payments contexts can still update the shared in-memory `members` array during this transition; those related details are not persisted through the Members API.
- Firebase authentication is not included. Keep the API local/private until token verification and owner authorization are implemented.
