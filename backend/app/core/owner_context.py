from uuid import UUID

from sqlalchemy.orm import Session


def current_owner_id(db: Session) -> UUID | None:
    """Return the owner established by the authenticated API dependency.

    Services are also called directly by unit tests and maintenance scripts, where
    no request owner is present; those calls intentionally receive None.
    """
    value = db.info.get("current_owner_id")
    return value if isinstance(value, UUID) else None
