# Firebase Authentication integration

This patch adds Firebase email/password and Google sign-in, email verification, password reset, server-side Firebase ID-token verification, and protected GymDashboard API routes.

## Important scope

The current database schema describes one gym managed by one owner. This implementation follows that design: one verified Firebase account can claim the single gym-owner slot per database deployment. The first claim is restricted by `OWNER_SIGNUP_EMAIL`. Existing gym data is attached to that first owner only during that explicit claim. A second Firebase account is rejected. This is **not** a multi-tenant SaaS schema; adding multiple gyms in one database would require an `owner_id` foreign key on each operational table and a separate data migration.

No Alembic migration is required for this patch. The existing `owners` table already contains `firebase_uid`, `full_name`, `email`, and login timestamps.

## 1. Configure Firebase

1. Open the Firebase console and create or select a project.
2. Under **Authentication → Sign-in method**, enable **Email/Password** and **Google**.
3. Under **Authentication → Settings → Authorized domains**, ensure your local development host is present (normally `localhost`).
4. In **Project settings → General**, create a Web App and copy its SDK configuration.
5. Under **Project settings → Service accounts**, generate a private key for the Admin SDK. Store it in `backend/secrets/firebase-service-account.json`. Do not commit this file.

Official references:
- https://firebase.google.com/docs/auth/web/start
- https://firebase.google.com/docs/auth/web/password-auth
- https://firebase.google.com/docs/auth/web/google-signin
- https://firebase.google.com/docs/admin/setup
- https://firebase.google.com/docs/auth/admin/verify-id-tokens

## 2. Configure the backend

From `D:\DFitness\DFitnessDashboard\backend`:

```powershell
Copy-Item .env.example .env -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force secrets | Out-Null
```

Put the downloaded service-account JSON at:

```text
backend/secrets/firebase-service-account.json
```

Add or update these values in `backend/.env` (keep the existing database URL and CORS values):

```dotenv
FIREBASE_PROJECT_ID=your-firebase-project-id
FIREBASE_SERVICE_ACCOUNT_PATH=./secrets/firebase-service-account.json
FIREBASE_CHECK_REVOKED=true
OWNER_SIGNUP_EMAIL=the-exact-email-you-will-use-to-own-this-gym
```

`OWNER_SIGNUP_EMAIL` must exactly match the verified email of the first Firebase account, ignoring letter case. It is a one-time owner-claim allowlist; after the first owner exists, only that Firebase UID can use this deployment.

Install the backend dependencies and restart FastAPI:

```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The Firebase Admin SDK verifies token signature, expiry, project audience and (with the configured setting) revocation status. The backend does not trust a `uid` or `owner_id` supplied in a request body. See Firebase's token-verification documentation for details.

## 3. Configure the frontend

From `D:\DFitness\DFitnessDashboard\frontend-dfitness`:

```powershell
npm install firebase@13.5.1
```

Copy `.env.example` to `.env.local` and fill in the Web App values from Firebase:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
VITE_FIREBASE_API_KEY=your-web-api-key
VITE_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your-firebase-project-id
VITE_FIREBASE_APP_ID=your-web-app-id
```

Restart the Vite dev server after changing environment variables.

## 4. Wrap the existing app at the React entry point

In `src/main.tsx`, keep the current dashboard import and root element, but wrap the current app component with the exported auth boundary. For example, change:

```tsx
<GymDashboardApp />
```

to:

```tsx
<AuthenticatedGymApp>
  <GymDashboardApp />
</AuthenticatedGymApp>
```

and add this import:

```tsx
import { AuthenticatedGymApp } from '@/auth/gym-auth'
```

Do not replace or rebuild your existing dashboard component. The wrapper displays the sign-in screen until Firebase authentication and the backend owner bootstrap both succeed. The existing dashboard topbar receives a sign-out control.

## 5. First owner login

1. Open the app and choose **Create account** using the exact `OWNER_SIGNUP_EMAIL` address.
2. Open the verification email and verify the address.
3. Return to the app and sign in (or click **I've verified — continue** if the session is still present).
4. The backend creates the owner record and associates existing audit, membership-creator, and payment-recorder references that were null with this first owner.
5. Sign out and sign back in once to verify the normal login path.

An account with another email cannot claim the database. A different Firebase UID is rejected after an owner has been registered.

## 6. Verification checklist

- Without a Firebase ID token, `GET /api/v1/members` returns HTTP 401.
- An invalid, expired, revoked, or disabled Firebase token is rejected.
- A valid but unverified email is rejected.
- A verified account with an email not matching `OWNER_SIGNUP_EMAIL` cannot claim an empty database.
- The allowlisted verified account can claim the database once.
- Existing member/plan/membership/payment/settings/reminder/report screens load after login.
- Member/plan/membership/payment/reminder activity created after login carries the owner ID; the activity API filters by that ID.
- A second Firebase UID cannot bootstrap or use the same database.
- Sign out returns the app to the login screen.

This is a first security milestone, not a production deployment sign-off. Keep the API private until you test it against your actual Firebase project, confirm HTTPS and production CORS origins, and review database backups and hosting secrets.
