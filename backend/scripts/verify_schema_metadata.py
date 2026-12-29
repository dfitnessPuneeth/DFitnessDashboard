"""Validate that every DBML table and PostgreSQL enum is registered in ORM metadata.

Run from the backend directory:
    python scripts/verify_schema_metadata.py

This checks model metadata only; it does not connect to PostgreSQL or apply migrations.
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.base import Base
import app.models  # noqa: F401 - make sure all model modules are registered

EXPECTED_TABLES = {
    "gym_settings",
    "owners",
    "members",
    "member_workout_goals",
    "plans",
    "memberships",
    "payments",
    "payment_events",
    "whatsapp_reminders",
    "owner_notifications",
    "audit_logs",
}

EXPECTED_ENUMS = {
    "duration_unit",
    "workout_goal",
    "gender",
    "membership_status",
    "payment_method",
    "payment_status",
    "reminder_status",
    "notification_type",
}

actual_tables = set(Base.metadata.tables)
actual_enums = {
    column.type.name
    for table in Base.metadata.tables.values()
    for column in table.columns
    if getattr(column.type, "native_enum", False)
}
payment_columns = set(Base.metadata.tables["payments"].columns.keys())

missing_tables = EXPECTED_TABLES - actual_tables
unexpected_tables = actual_tables - EXPECTED_TABLES
missing_enums = EXPECTED_ENUMS - actual_enums
unexpected_enums = actual_enums - EXPECTED_ENUMS

errors: list[str] = []
if missing_tables:
    errors.append(f"Missing tables: {sorted(missing_tables)}")
if unexpected_tables:
    errors.append(f"Unexpected tables: {sorted(unexpected_tables)}")
if missing_enums:
    errors.append(f"Missing enums: {sorted(missing_enums)}")
if unexpected_enums:
    errors.append(f"Unexpected enums: {sorted(unexpected_enums)}")
if "amount_paise" not in payment_columns:
    errors.append("payments.amount_paise is missing")
if "amount_rupees" in payment_columns:
    errors.append("payments.amount_rupees is present; expected the paise-based name")

if errors:
    print("ORM metadata validation: FAILED")
    for error in errors:
        print(f"- {error}")
    raise SystemExit(1)

print("ORM metadata validation: PASS")
print(f"Tables: {len(actual_tables)}")
print(f"PostgreSQL enums: {len(actual_enums)}")
print("Payment amount column: payments.amount_paise")
print("Note: this does not verify the live database or migration history.")
