from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.plan import PlanCreate, PlanListResponse, PlanRead, PlanUpdate
from app.services.plan_service import (
    PlanConflictError,
    PlanNotFoundError,
    create_plan,
    get_plan,
    list_plans,
    update_plan,
)

router = APIRouter(prefix="/plans", tags=["plans"])


def _raise_api_error(exc: Exception) -> None:
    if isinstance(exc, PlanNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, PlanConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=PlanRead, status_code=status.HTTP_201_CREATED, summary="Create a plan")
def create_plan_endpoint(payload: PlanCreate, db: Session = Depends(get_db)) -> PlanRead:
    try:
        return create_plan(db, payload)
    except PlanConflictError as exc:
        _raise_api_error(exc)


@router.get("", response_model=PlanListResponse, summary="List plans")
def list_plans_endpoint(
    search: str | None = Query(default=None, max_length=120),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PlanListResponse:
    plans, total = list_plans(
        db,
        search=search,
        is_active=is_active,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size
    return PlanListResponse(
        items=plans,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{plan_id}", response_model=PlanRead, summary="Get a plan")
def get_plan_endpoint(plan_id: UUID, db: Session = Depends(get_db)) -> PlanRead:
    try:
        return get_plan(db, plan_id)
    except PlanNotFoundError as exc:
        _raise_api_error(exc)


@router.patch("/{plan_id}", response_model=PlanRead, summary="Update a plan")
def update_plan_endpoint(
    plan_id: UUID,
    payload: PlanUpdate,
    db: Session = Depends(get_db),
) -> PlanRead:
    try:
        return update_plan(db, plan_id, payload)
    except (PlanNotFoundError, PlanConflictError) as exc:
        _raise_api_error(exc)
