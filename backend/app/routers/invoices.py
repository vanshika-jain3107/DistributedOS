"""Invoices API router."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.models.invoice import PaymentStatus
from app.models.user import User
from app.schemas.billing import InvoiceCreate, InvoiceDetailResponse, InvoiceResponse
from app.services import billing_service

router = APIRouter(prefix="/api/invoices", tags=["Invoices"])


@router.get("", response_model=list[InvoiceResponse])
def list_invoices(
    status_filter: PaymentStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[InvoiceResponse]:
    """List invoices (Admin sees all; Salesperson sees assigned retailers only)."""
    return billing_service.list_invoices(db, current_user, status_filter=status_filter)


@router.get("/{invoice_id}", response_model=InvoiceDetailResponse)
def get_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceDetailResponse:
    """Get invoice detail including order line items and payment history."""
    return billing_service.get_invoice_detail(db, invoice_id, current_user)


@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvoiceResponse:
    """Generate an invoice for a confirmed order with configurable Net terms."""
    return billing_service.create_invoice(db, current_user, payload)


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> Response:
    """Delete an unpaid invoice (Admin only)."""
    billing_service.delete_invoice(db, invoice_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
