# GymDashboard Reports PostgreSQL GROUP BY Fix

## What this fixes

The Reports summary endpoint failed in PostgreSQL with SQLSTATE `42803` while running the daily revenue aggregation. SQLAlchemy was binding the `Asia/Kolkata` timezone separately in the selected date expression and the `GROUP BY` expression. PostgreSQL therefore did not treat the two parameterized expressions as the same grouping expression.

The report service now renders the fixed timezone as a SQL literal in `_local_calendar_date`, making the generated expression identical in `SELECT`, `WHERE`, `GROUP BY`, and `ORDER BY`.

## Files

- `backend/app/services/report_service.py`
- `backend/tests/test_reports.py` (adds a PostgreSQL-dialect SQL compilation regression test)

## Installation

Extract this ZIP into:

`D:\DFitness\DFitnessDashboard`

Allow the two files to be overwritten. No `.env` changes, dependency installation, frontend changes, or Alembic migration are required.

## Verification

From the backend directory with the virtual environment active:

```powershell
python -m pytest tests/test_reports.py -q
```

Then restart Uvicorn (or let `--reload` reload the changed service) and check:

`GET http://127.0.0.1:8000/api/v1/reports/summary?range=30d`

Also open the Reports screen and switch through the available report ranges.

## Validation performed for this patch

- PostgreSQL dialect SQL compilation regression test confirms the timezone expression is rendered identically and has no separate timezone bind parameter.
- Complete backend test suite: 59 passed using a temporary SQLite URL for test isolation.
- Python compilation and ZIP integrity checks passed.

The SQL was compiled against PostgreSQL's dialect, but the patch was not executed against the user's local PostgreSQL instance; please verify the endpoint locally after applying it.
