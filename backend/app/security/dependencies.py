from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.gym import Owner
from app.security.firebase import get_firebase_identity


def get_current_owner(
    identity: dict = Depends(get_firebase_identity),
    db: Session = Depends(get_db),
) -> Owner:
    uid = identity.get("uid") or identity.get("sub")
    owners = list(db.scalars(select(Owner).order_by(Owner.created_at).limit(2)).all())
    if len(owners) > 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This database has multiple gym owners configured; single-owner access is disabled.",
        )
    if not owners or owners[0].firebase_uid != uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This Firebase account is not registered as the gym owner. Complete the owner setup first.",
        )

    owner = owners[0]
    # The request-scoped Session is shared by FastAPI dependencies and the
    # endpoint's service call. Services use this server-derived ID for audit
    # attribution; clients never submit an owner_id.
    db.info["current_owner_id"] = owner.id
    return owner
