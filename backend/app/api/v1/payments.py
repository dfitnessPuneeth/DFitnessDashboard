from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import PaymentMethod, PaymentStatus
from app.schemas.payment import (
    PaymentCancelRequest,
    PaymentCreate,
    PaymentListResponse,
    PaymentRead,
)
from app.services.payment_service import (
    PaymentConflictError,
    PaymentNotFoundError,
    PaymentValidationError,
    cancel_pending_payment,
    create_payment,
    get_payment,
    list_payments,
)

router = APIRouter(prefix="/payments", tags=["payments"])


def _raise_api_error(exc: Exception) -> None:
    if isinstance(exc, PaymentNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, PaymentConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, PaymentValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    raise exc


@router.post("", response_model=PaymentRead, status_code=status.HTTP_201_CREATED, summary="Record a membership payment")
def create_payment_endpoint(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
) -> PaymentRead:
    try:
        return create_payment(db, payload)
    except (PaymentConflictError, PaymentValidationError) as exc:
        _raise_api_error(exc)


@router.get("", response_model=PaymentListResponse, summary="List payments")
def list_payments_endpoint(
    search: Annotated[str | None, Query(max_length=120)] = None,
    membership_id: UUID | None = None,
    payment_status: PaymentStatus | None = Query(default=None, alias="status"),
    method: PaymentMethod | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaymentListResponse:
    payments, total = list_payments(
        db,
        search=search,
        membership_id=membership_id,
        payment_status=payment_status,
        method=method,
        page=page,
        page_size=page_size,
    )
    return PaymentListResponse(
        items=payments,
        total=total,
        page=page,
        page_size=page_size,
        pages=(total + page_size - 1) // page_size,
    )


@router.get("/{payment_id}", response_model=PaymentRead, summary="Get a payment")
def get_payment_endpoint(
    payment_id: UUID,
    db: Session = Depends(get_db),
) -> PaymentRead:
    try:
        return get_payment(db, payment_id)
    except PaymentNotFoundError as exc:
        _raise_api_error(exc)


@router.post("/{payment_id}/cancel", response_model=PaymentRead, summary="Cancel a pending online payment request")
def cancel_payment_endpoint(
    payment_id: UUID,
    payload: PaymentCancelRequest,
    db: Session = Depends(get_db),
) -> PaymentRead:
    try:
        return cancel_pending_payment(db, payment_id, payload.reason)
    except (PaymentNotFoundError, PaymentConflictError, PaymentValidationError) as exc:
        _raise_api_error(exc)
