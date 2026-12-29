from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.activity import ActivityActionGroup, ActivityEntityType, ActivityListResponse
from app.services.activity_service import list_activity

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("", response_model=ActivityListResponse, summary="List persisted activity audit events")
def get_activity(
    entity_type: Annotated[ActivityEntityType | None, Query(alias="entity_type")] = None,
    action: ActivityActionGroup | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ActivityListResponse:
    items, total = list_activity(
        db,
        entity_type=entity_type,
        action=action,
        from_date=from_date,
        to_date=to_date,
        page=page,
        page_size=page_size,
    )
    return ActivityListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )
