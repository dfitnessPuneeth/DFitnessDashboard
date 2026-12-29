# GymDashboard — Payments API + Frontend Integration

This patch connects the existing React Payments screen to the FastAPI/PostgreSQL backend.
It does not add or modify database tables and does not require an Alembic migration.

## Install

1. Stop the FastAPI and Vite development servers.
2. Extract this ZIP into `D:\DFitness\DFitnessDashboard` (project root).
3. Allow the included files to be overwritten. Do not overwrite `.env` files.
4. Ensure `backend/app/models/payment.py` uses `amount_paise`, matching the applied migration.

## Backend files

- `backend/app/api/v1/payments.py`
- `backend/app/api/router.py` (adds the payment router while retaining existing routers)
- `backend/app/schemas/payment.py`
- `backend/app/services/payment_service.py`
- `backend/app/models/payment.py` (keeps the ORM mapping aligned with `amount_paise`)
- `backend/tests/test_payment_schemas.py`

## Frontend files

- `frontend-dfitness/src/pages/payments/payments-api.ts`
- `frontend-dfitness/src/pages/payments/payments-context.tsx`
- `frontend-dfitness/src/pages/payments/payments-page.tsx`
- `frontend-dfitness/src/pages/payments/types.ts`
- `frontend-dfitness/src/pages/memberships/memberships-context.tsx` (removes the old demo-only `markMembershipPaid` bridge)

## API

- `POST /api/v1/payments` — record an offline successful payment or create a pending online payment request.
- `GET /api/v1/payments` — list/search/filter/paginate payment records.
- `GET /api/v1/payments/{payment_id}` — retrieve a payment.
- `POST /api/v1/payments/{payment_id}/cancel` — cancel a pending online payment request.

The client never supplies the amount. The backend copies `memberships.price` (stored in paise) into `payments.amount_paise`.

## Payment behavior in this milestone

- Cash, UPI, card, bank transfer, cheque and other offline methods are recorded as `succeeded`. The payment row and membership transition to `paid` are committed in one database transaction.
- An `online_link` method creates a persisted `pending` payment request only. No gateway is configured in this project milestone, so no provider ID, expiry or checkout URL is fabricated. The membership remains `pending_payment`.
- A pending online payment request can be cancelled. The UI no longer contains browser controls to simulate success, failure or expiry.
- Online success/failure/expiry must be implemented later through a real provider integration, signature-verified webhook handling, and idempotent `payment_events` processing. Do not expose a browser/API action that can mark an online payment successful.
- A successful offline payment creates an owner notification and audit entries for both payment and membership. `recorded_by` / audit `owner_id` remain null until Firebase owner authentication is connected.
- Refund processing is not implemented. Cancelling a membership does not refund a successful payment.

## Run backend tests and API

```powershell
cd D:\DFitness\DFitnessDashboard\backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests/test_payment_schemas.py -q
uvicorn app.main:app --reload
```

Then run the frontend:

```powershell
cd D:\DFitness\DFitnessDashboard\frontend-dfitness
npm run build
npm run dev
```

## Acceptance checks

1. Existing payment rows load from PostgreSQL (empty state is valid when the table is empty).
2. Record a cash/UPI payment for a pending membership. Confirm `payments.status = succeeded`, `payments.amount_paise` equals `memberships.price`, and the membership transitions to `paid` with `paid_at` set.
3. Refresh the browser and verify both payment and membership states persist.
4. Try recording a second payment for the same paid membership; the API must reject it.
5. Create an online payment request. It should persist as `pending`, have no fake checkout URL, and leave the membership pending.
6. Cancel that pending request. It should persist as `cancelled`; the membership should remain pending, allowing a replacement payment attempt.
7. Verify search, filters, sorting and pagination in the existing UI.
8. Open the member profile and verify its payment history is derived from the persisted payment records.

## Scope limitations

Firebase authentication and owner authorization are not implemented. Keep the API local/private. Razorpay (or another gateway), real payment-link creation, webhook signature validation, payment-event processing, refunds, and automated expiry remain future work.
