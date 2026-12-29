"""Insert the six demo catalog plans from the original frontend mock data.

This is opt-in and idempotent by case-insensitive plan name. It never overwrites
an existing plan. Run from the backend directory with its virtual environment
activated: python scripts/seed_demo_plans.py
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models.catalog import Plan
from app.models.enums import DurationUnit


DEMO_PLANS = [
    {
        "name": "Monthly Fitness",
        "description": "Flexible one-month access for members building a consistent routine.",
        "duration_value": 1,
        "duration_unit": DurationUnit.month,
        "price_paise": 150_000,
        "is_active": True,
    },
    {
        "name": "Monthly Strength",
        "description": "Monthly gym access for strength and conditioning sessions.",
        "duration_value": 1,
        "duration_unit": DurationUnit.month,
        "price_paise": 150_000,
        "is_active": True,
    },
    {
        "name": "Quarterly Fitness",
        "description": "Three months of access for members committed to longer-term progress.",
        "duration_value": 3,
        "duration_unit": DurationUnit.month,
        "price_paise": 400_000,
        "is_active": True,
    },
    {
        "name": "Annual Pro",
        "description": "Full-year gym access with one upfront membership payment.",
        "duration_value": 1,
        "duration_unit": DurationUnit.year,
        "price_paise": 1_200_000,
        "is_active": True,
    },
    {
        "name": "Day Pass",
        "description": "Single-day access for visitors and trial sessions.",
        "duration_value": 1,
        "duration_unit": DurationUnit.day,
        "price_paise": 25_000,
        "is_active": True,
    },
    {
        "name": "Legacy 6-Month Plan",
        "description": "An older package retained for historical membership records.",
        "duration_value": 6,
        "duration_unit": DurationUnit.month,
        "price_paise": 650_000,
        "is_active": False,
    },
]


def main() -> None:
    inserted = 0
    skipped = 0
    with SessionLocal() as db:
        try:
            for values in DEMO_PLANS:
                existing_id = db.scalar(
                    select(Plan.id).where(func.lower(Plan.name) == values["name"].lower())
                )
                if existing_id is not None:
                    skipped += 1
                    continue
                db.add(Plan(**values))
                inserted += 1
            db.commit()
        except Exception:
            db.rollback()
            raise

    print(f"Demo plan seed complete. Inserted: {inserted}; skipped existing: {skipped}.")


if __name__ == "__main__":
    main()
