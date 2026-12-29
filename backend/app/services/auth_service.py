from datetime import datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit import AuditLog
from app.models.catalog import Membership
from app.models.gym import Owner
from app.models.payment import Payment


OWNER_BOOTSTRAP_LOCK_KEY = 724_202_612


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _normalise_email(value: str) -> str:
    return value.strip().casefold()


def _display_name(identity: dict, requested_name: str | None) -> str:
    name = (requested_name or identity.get("name") or "").strip()
    if not name:
        email = str(identity.get("email", "owner"))
        name = email.split("@", 1)[0].replace(".", " ").replace("_", " ").title()
    return name[:200]


def bootstrap_owner(
    db: Session,
    identity: dict,
    requested_name: str | None = None,
) -> Owner:
    """Claim the existing single-gym dataset for its one verified owner.

    The first claim is gated by OWNER_SIGNUP_EMAIL. A database advisory lock
    prevents two different Firebase accounts from winning the first-login race.
    """
    uid = str(identity.get("uid") or identity.get("sub") or "").strip()
    email = str(identity.get("email") or "").strip()
    if not uid or not email or identity.get("email_verified") is not True:
        raise HTTPException(status_code=403, detail="A verified Firebase identity is required.")

    if db.bind is not None and db.bind.dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:lock_key)"),
            {"lock_key": OWNER_BOOTSTRAP_LOCK_KEY},
        )

    owners = list(db.scalars(select(Owner).order_by(Owner.created_at).with_for_update()).all())
    if len(owners) > 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="More than one gym owner is configured. Contact the system administrator.",
        )

    now = _utc_now()
    if owners:
        owner = owners[0]
        if owner.firebase_uid != uid:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This deployment already has a different gym owner account.",
            )
        owner.email = email
        owner.full_name = _display_name(identity, requested_name)
        owner.last_login_at = now
        owner.updated_at = now
    else:
        allowed_email = settings.owner_signup_email
        if not allowed_email:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Initial owner setup is disabled. Configure OWNER_SIGNUP_EMAIL in backend/.env.",
            )
        if _normalise_email(email) != _normalise_email(allowed_email):
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This email address is not allowed to claim the gym owner account.",
            )
        owner = Owner(
            firebase_uid=uid,
            full_name=_display_name(identity, requested_name),
            email=email,
            last_login_at=now,
        )
        db.add(owner)
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The owner account could not be created because the email is already registered.",
            ) from exc

        # Existing local gym records predate authentication. This product's
        # current schema is single-gym/single-owner, so the explicitly allowed
        # first owner adopts those legacy rows once; future activity records are
        # stamped with the authenticated owner by the service layer.
        db.execute(update(AuditLog).where(AuditLog.owner_id.is_(None)).values(owner_id=owner.id))
        db.execute(update(Membership).where(Membership.created_by.is_(None)).values(created_by=owner.id))
        db.execute(update(Payment).where(Payment.recorded_by.is_(None)).values(recorded_by=owner.id))

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The owner profile conflicts with an existing account.",
        ) from exc
    db.refresh(owner)
    return owner

