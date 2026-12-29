from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.gym import Owner
from app.schemas.auth import OwnerBootstrapRequest, OwnerRead
from app.security.dependencies import get_current_owner
from app.security.firebase import get_firebase_identity
from app.services.auth_service import bootstrap_owner

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/bootstrap", response_model=OwnerRead, summary="Register or refresh the single gym owner profile")
def bootstrap_owner_endpoint(
    payload: OwnerBootstrapRequest,
    identity: dict = Depends(get_firebase_identity),
    db: Session = Depends(get_db),
) -> OwnerRead:
    return bootstrap_owner(db, identity, payload.full_name)


@router.get("/me", response_model=OwnerRead, summary="Get the authenticated gym owner")
def get_current_owner_endpoint(owner: Owner = Depends(get_current_owner)) -> OwnerRead:
    return owner
