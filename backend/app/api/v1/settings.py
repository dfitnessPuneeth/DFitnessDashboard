from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.gym_settings import GymSettingsRead, GymSettingsUpdate
from app.services.gym_settings_service import (
    GymSettingsValidationError,
    get_gym_settings,
    update_gym_settings,
)

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=GymSettingsRead, summary="Get gym settings")
def get_settings_endpoint(db: Session = Depends(get_db)) -> GymSettingsRead:
    return get_gym_settings(db)


@router.patch("", response_model=GymSettingsRead, summary="Update gym settings")
def update_settings_endpoint(
    payload: GymSettingsUpdate,
    db: Session = Depends(get_db),
) -> GymSettingsRead:
    try:
        return update_gym_settings(db, payload)
    except GymSettingsValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
