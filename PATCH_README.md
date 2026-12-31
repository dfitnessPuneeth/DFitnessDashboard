# DFitness Firebase service-account JSON secret patch

This patch adds support for loading the Firebase Admin service-account JSON from an environment variable. It preserves the existing local `FIREBASE_SERVICE_ACCOUNT_PATH` workflow and Application Default Credentials fallback.

## Files in this patch

- `backend/app/core/config.py`: adds `FIREBASE_SERVICE_ACCOUNT_JSON` and retains the Neon migration URL setting.
- `backend/app/security/firebase.py`: prefers the JSON secret, validates its structure and Firebase project ID, then falls back to the existing file-path and Application Default Credentials options.
- `backend/tests/test_firebase_auth.py`: adds tests for valid and invalid JSON secret parsing.
- `backend/.env.example`: documents how hosted deployments should use the secret.

## Apply

1. Extract this ZIP into the repository root (`D:\DFitness\DFitnessDashboard`) and allow the `backend` folder to merge.
2. Do not replace or upload your real `backend/.env` file.
3. Review the changes with `git diff`.
4. From the repository root, run:

   ```powershell
   git status --short
   git diff --check
   ```

5. Run the backend tests in your activated virtual environment:

   ```powershell
   cd backend
   pytest tests/test_firebase_auth.py -q
   ```

6. Return to the repository root, commit, and push:

   ```powershell
   cd ..
   git add backend/app/core/config.py backend/app/security/firebase.py backend/tests/test_firebase_auth.py backend/.env.example
   git commit -m "Support Firebase Admin service account secret in hosted deployments"
   git push
   ```

## FastAPI Cloud secret setup (after the code is deployed)

1. In the production Firebase project, open Project settings -> Service accounts -> Firebase Admin SDK.
2. Generate a new private key and download the JSON file.
3. Open the JSON locally in a text editor. Copy its entire contents, including the opening and closing braces.
4. In FastAPI Cloud, add `FIREBASE_SERVICE_ACCOUNT_JSON` and mark it as a Secret. Paste the complete JSON contents as the value. Do not add extra quotes around the JSON.
5. Ensure `FIREBASE_PROJECT_ID` is the `project_id` from that same JSON file and matches the production Firebase web project.
6. Remove `FIREBASE_SERVICE_ACCOUNT_PATH` from the FastAPI Cloud environment if it was set. The JSON secret takes precedence, but the cloud should not rely on a local file path.
7. Save and redeploy the application.
8. Keep the downloaded JSON file outside the repository, never commit it, and delete temporary copies when no longer needed.

The service-account JSON is a backend-only credential. Never put it in Vercel or any `VITE_` variable, and never paste it into chat.

## Local development

Continue using `FIREBASE_SERVICE_ACCOUNT_PATH=./secrets/firebase-service-account.json` in your private local `backend/.env`. The JSON environment variable is optional and takes precedence only when populated.
