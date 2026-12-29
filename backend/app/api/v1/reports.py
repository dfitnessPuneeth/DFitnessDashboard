from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.report import ReportRange, ReportSummary
from app.services.report_service import get_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary", response_model=ReportSummary, summary="Get dashboard reports")
def get_report_summary(
    report_range: Annotated[ReportRange, Query(alias="range")] = "30d",
    db: Session = Depends(get_db),
) -> ReportSummary:
    return get_report(db, report_range)
