DFitness – Google Account Chooser Fix

Purpose
Google sign-in was reusing the browser's previously selected Google account.
This patch configures Google OAuth with prompt=select_account so the account
chooser appears whenever the user clicks Continue with Google.

Apply
1. Extract this ZIP into D:\DFitness\DFitnessDashboard.
2. Allow the included file to overwrite the existing file:
   frontend-dfitness\src\auth\gym-auth.tsx
3. Restart the Vite dev server (Ctrl+C, then npm run dev).
4. Sign out in DFitness and click Continue with Google.

Expected result
Google should display an account chooser, allowing the user to select an
existing Google account or use another account. The chooser is controlled by
Google; accounts already signed into the browser may appear as choices.

Notes
- Firebase signOut() ends the Firebase app session; it does not sign the user
  out of Google/Gmail in the browser. This is normal and intentional.
- This change affects Google sign-in only. Email/password sign-in continues to
  use the email entered in the DFitness sign-in form.
- This is a focused patch based on the TypeScript-fixed gym-auth.tsx from the
  authentication integration. It does not change backend code or database data.
