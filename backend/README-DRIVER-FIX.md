# PostgreSQL driver fix for Windows

This overlay switches the synchronous SQLAlchemy PostgreSQL driver from Psycopg 3 to pg8000. pg8000 is a pure-Python DBAPI driver and avoids Psycopg's native libpq DLL dependency. SQLAlchemy documents the connection URL as `postgresql+pg8000://...`.

## Apply

1. Stop the Uvicorn process with Ctrl+C.
2. Extract these files into the existing `backend` folder, overwriting `requirements.txt` and `.env.example`. Do not overwrite your `.env` file.
3. Update the existing `.env` file's `DATABASE_URL` driver prefix from `postgresql+psycopg://` to `postgresql+pg8000://`, preserving your actual username, password, host, port, and database name.
4. In the activated virtual environment, run:

   ```powershell
   python -m pip uninstall -y psycopg psycopg-binary psycopg-c
   python -m pip install -r requirements.txt
   ```

5. Start the API again:

   ```powershell
   uvicorn app.main:app --reload
   ```

6. Check `http://127.0.0.1:8000/api/v1/health`, then `http://127.0.0.1:8000/api/v1/health/database`.

The first endpoint checks that FastAPI is running. The second requires PostgreSQL to be running and the database credentials to be correct.

## Notes

- This change does not alter SQLAlchemy models, migrations, or the database schema.
- `pg8000` uses SQLAlchemy's `postgresql+pg8000` dialect; SQLAlchemy's PostgreSQL dialect documentation lists it as a supported driver.
- Do not run Alembic migrations yet; the existing DBML amount-column discrepancy still needs comparison with the canonical `db/schema.sql`.
