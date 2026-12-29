from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.overview import OverviewSummary
from app.services.overview_service import get_overview

router = APIRouter(prefix="/overview", tags=["overview"])


@router.get("/summary", response_model=OverviewSummary, summary="Get live gym overview")
def get_overview_summary(db: Session = Depends(get_db)) -> OverviewSummary:
    return get_overview(db)
