"""Payments API router."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.billing import PaymentCreate, PaymentResponse
from app.services import billing_service

router = APIRouter(prefix="/api/payments", tags=["Payments"])


@router.get("", response_model=list[PaymentResponse])
def list_payments(
    invoice_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PaymentResponse]:
    """List recorded payments (Admin sees all; Salesperson sees assigned retailers)."""
    return billing_service.list_payments(db, current_user, invoice_id=invoice_id)


@router.post("", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def record_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaymentResponse:
    """Record a partial or full payment atomically."""
    return billing_service.record_payment(db, current_user, payload)
