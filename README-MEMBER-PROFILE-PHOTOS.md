# DFitness – Member Profile Photos (Google Drive)

This patch adds one optional profile photo per member using the existing Add/Edit Member flow. It supports file upload and live camera capture. This Google Drive version replaces the earlier Cloudflare R2 proposal; use this archive only and do not apply the R2 archive as well. No Cloudflare bucket or R2 billing setup is required.

## Architecture

- The gym owner connects the **same Google account** used for the DFitness Firebase owner login through a separate server-side Google OAuth flow.
- Google Drive stores images in a private folder named `DFitness Member Photos` in the owner's My Drive.
- PostgreSQL stores the Google Drive file ID in the existing `members.photo_path` column and stores MIME type, byte size and update time in the new nullable metadata columns.
- The Google OAuth refresh token is encrypted with Fernet before it is stored in PostgreSQL. The Fernet key and OAuth client secret stay in `backend/.env`.
- FastAPI is the only component that accesses Google Drive. The browser never receives Google OAuth tokens, Drive credentials or shareable image URLs.
- The application requests only `openid`, `email` and the narrow `https://www.googleapis.com/auth/drive.file` scope. The Drive scope permits the app to create and manage the folder/files it creates, rather than access the owner's entire Drive.
- JPEG, PNG and WebP uploads are decoded and re-encoded server-side to square WebP (512 × 512), with EXIF metadata removed and a 200 KB hard ceiling. Original uploads are limited to 5 MB.
- Existing member CRUD remains usable without a photo.

## 1. Enable Google Drive API

You can reuse the Google Cloud project that backs your Firebase project if that is convenient; a separate project also works.

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Select the intended project.
3. Open **APIs & Services → Library**.
4. Find **Google Drive API** and click **Enable**.

## 2. Configure the OAuth consent screen

1. Open **Google Auth Platform → Branding** (or the OAuth consent screen page shown in your Cloud Console).
2. Configure the app name as `DFitness`, add a support email and developer contact email.
3. Choose **External** if the Google account is not within a Google Workspace organisation controlled by the Cloud project.
4. In **Data Access**, declare the scopes requested by this app:
   - `openid`
   - `email`
   - `https://www.googleapis.com/auth/drive.file`
5. While the app is in **Testing**, add the exact Google account email used by the DFitness gym owner under **Test users**.

Google classifies `drive.file` as a narrow per-file scope and recommends it instead of broad Drive access. See [Drive API scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth).

**Testing-mode token lifetime:** Google documents that authorizations for External apps in Testing expire after seven days when the app requests scopes beyond basic profile/email. That includes this Drive integration. For ongoing use, plan to move the OAuth app to **In production** once your consent-screen details are ready. Google may display an unverified-app warning or require additional steps depending on the project's verification status. See [Google OAuth refresh-token expiration](https://developers.google.com/identity/protocols/oauth2#expiration).

## 3. Create a Web application OAuth client

1. Open **Google Auth Platform → Clients** (or **APIs & Services → Credentials**).
2. Choose **Create OAuth client ID**.
3. Application type: **Web application**.
4. Name: `DFitness Local Backend`.
5. Add this exact **Authorized redirect URI**:

   `http://127.0.0.1:8000/api/v1/integrations/google-drive/callback`

6. Create the client and copy its Client ID and Client Secret. Keep the client secret private.

The redirect URI must match exactly, including host, port and path. Localhost/loopback HTTP URIs are permitted for local development. For production, use an HTTPS callback URL on your deployed backend. See [Google's web-server OAuth guide](https://developers.google.com/identity/protocols/oauth2/web-server).

## 4. Generate the token-encryption key

From the backend virtual environment / backend directory, run:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the generated key into `backend/.env`. Do not regenerate it after tokens have been stored, or the backend will no longer be able to decrypt the saved refresh token. Back it up securely alongside your deployment secrets.

## 5. Configure `backend/.env`

Add the following values. Do not put these in `frontend-dfitness/.env.local` and do not commit them to Git.

```dotenv
GOOGLE_DRIVE_CLIENT_ID=your-google-oauth-client-id
GOOGLE_DRIVE_CLIENT_SECRET=your-google-oauth-client-secret
GOOGLE_DRIVE_REDIRECT_URI=http://127.0.0.1:8000/api/v1/integrations/google-drive/callback
GOOGLE_DRIVE_FRONTEND_ORIGIN=http://localhost:5173
GOOGLE_DRIVE_FOLDER_NAME=DFitness Member Photos
GOOGLE_DRIVE_TOKEN_ENCRYPTION_KEY=your-generated-fernet-key
```

`GOOGLE_DRIVE_FRONTEND_ORIGIN` must match the browser origin exactly and must also appear in `CORS_ORIGINS`. The default Vite address is `http://localhost:5173`. If you open the frontend as `http://127.0.0.1:5173`, change both values to that origin.

Keep your existing Firebase and PostgreSQL variables unchanged.

## 6. Install backend dependencies and migrate

```powershell
cd D:\DFitness\DFitnessDashboard\backend
python -m pip install -r requirements.txt
alembic current
alembic upgrade head
```

The migration chain contains:

- `20261229_01`: three nullable member photo metadata columns.
- `20261229_02`: the owner-scoped Google Drive OAuth integration table.

The chain expects the prior project revision `3b5ead0f1ca0`. If `alembic current` reports a different revision, stop and reconcile the migration chain before applying changes; do not stamp the database manually. If the photo metadata migration `20261229_01` is already applied, Alembic applies only `20261229_02`.

## 7. Connect Google Drive in DFitness

1. Start FastAPI and the Vite frontend.
2. Sign in to DFitness using the registered gym-owner account.
3. Open **Settings → Google Drive storage**.
4. Click **Connect Google Drive**.
5. Select the exact same Google account email used by the registered DFitness owner.
6. Review and approve the requested permissions.
7. Return to DFitness. Settings should show the connected account and private folder name.

This is a separate OAuth grant from Firebase Google Sign-In. Firebase authentication does not automatically grant Google Drive API access.

## 8. Start the application

Backend terminal:

```powershell
cd D:\DFitness\DFitnessDashboard\backend
python -m uvicorn app.main:app --reload
```

Frontend terminal:

```powershell
cd D:\DFitness\DFitnessDashboard\frontend-dfitness
npm run build
npm run dev
```

## 9. Test member photos

1. Confirm Settings shows Google Drive connected.
2. Open **Members → Add a member**.
3. Select **Upload photo** or **Click picture**. Camera access requires localhost or HTTPS and browser camera permission.
4. Save the member. The member record is created first; then its compressed profile photo is uploaded.
5. Confirm the image appears in the member list and member profile.
6. Replace the image, then remove it and confirm the initials fallback returns.
7. Open Google Drive → My Drive → `DFitness Member Photos`. The stored items should be WebP images with app-generated filenames.

## API routes

- `POST /api/v1/integrations/google-drive/connect` – authenticated; returns an OAuth authorization URL.
- `GET /api/v1/integrations/google-drive/status` – authenticated; returns connected status and the Google account email.
- `GET /api/v1/integrations/google-drive/callback` – Google OAuth callback; protected by a one-time, expiring state stored as a hash in PostgreSQL.
- `PUT /api/v1/members/{member_id}/photo` – authenticated upload/replace (`multipart/form-data`, field `file`).
- `GET /api/v1/members/{member_id}/photo` – authenticated retrieval through FastAPI; no public Drive URLs.
- `DELETE /api/v1/members/{member_id}/photo` – authenticated removal.

## Tests

```powershell
python -m pytest tests/test_member_photo_processing.py tests/test_google_drive_tokens.py -q
```

These tests validate image processing and refresh-token encryption. They do not make a live Google OAuth connection or upload to the owner's Drive; those require the owner's Cloud project credentials and consent.

## Operational notes

- The browser never uploads directly to Drive. It sends the original image to FastAPI; FastAPI validates, re-encodes, and uploads the WebP bytes.
- The Drive folder is private by default. The implementation does not add public permissions or create shareable links.
- A single current photo is stored per member. Replacing a photo commits the new file ID to PostgreSQL before attempting to delete the old Drive file.
- Removing a photo clears database metadata before best-effort deletion from Drive. If Google Drive is unavailable, the image can remain orphaned in the private folder, but it is no longer reachable through the DFitness member-photo API.
- If access is revoked, a refresh token expires, or the Google account changes, reconnect from Settings. Do not delete the Fernet key or the encrypted token row while photos still refer to Drive file IDs.
- Keep the gym owner's Google account in good standing and monitor its remaining Drive storage, which is shared with other Google services.
