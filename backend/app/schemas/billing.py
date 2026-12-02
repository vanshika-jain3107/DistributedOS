"""Pydantic v2 schemas for Invoices, Payments, and Overdue Collections."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.invoice import PaymentStatus
from app.models.payment import PaymentMode
from app.schemas.order import OrderItemResponse


class InvoiceCreate(BaseModel):
    """Payload to generate an invoice for a confirmed order."""

    order_id: int = Field(..., gt=0)
    net_days: int = Field(default=30, ge=0, le=365)
    due_date: date | None = None


class PaymentCreate(BaseModel):
    """Payload to record a full or partial payment against an invoice."""

    invoice_id: int = Field(..., gt=0)
    amount_paid: Decimal = Field(..., gt=Decimal("0.00"), max_digits=10, decimal_places=2)
    payment_mode: PaymentMode


class PaymentResponse(BaseModel):
    """Payment record representation."""

    payment_id: int
    invoice_id: int
    retailer_id: int
    retailer_name: str | None = None
    payment_date: datetime
    amount_paid: Decimal
    payment_mode: PaymentMode
    recorded_by: int
    recorded_by_name: str | None = None

    model_config = ConfigDict(from_attributes=True)


class InvoiceResponse(BaseModel):
    """Invoice summary representation."""

    invoice_id: int
    order_id: int
    retailer_id: int
    retailer_name: str | None = None
    invoice_date: date
    due_date: date
    total_amount: Decimal
    paid_amount: Decimal
    outstanding_amount: Decimal
    payment_status: PaymentStatus

    model_config = ConfigDict(from_attributes=True)


class InvoiceDetailResponse(InvoiceResponse):
    """Detailed invoice representation including line items and payment history."""

    retailer_contact: str | None = None
    retailer_phone: str | None = None
    retailer_address: str | None = None
    items: list[OrderItemResponse] = []
    payments: list[PaymentResponse] = []


class OverdueInvoiceItem(BaseModel):
    """Overdue invoice entry with aging bucket classification."""

    invoice_id: int
    order_id: int
    retailer_id: int
    retailer_name: str
    retailer_phone: str | None = None
    invoice_date: date
    due_date: date
    total_amount: Decimal
    paid_amount: Decimal
    outstanding_amount: Decimal
    payment_status: PaymentStatus
    days_past_due: int
    aging_bucket: str


class AgingBucketSummary(BaseModel):
    """Aggregated overdue count and amount for an aging bucket."""

    bucket: str
    count: int
    total_outstanding: Decimal


class OverdueCollectionsResponse(BaseModel):
    """Collections follow-up report with bucket summaries and severity-sorted items."""

    total_overdue_amount: Decimal
    total_overdue_count: int
    buckets: list[AgingBucketSummary]
    items: list[OverdueInvoiceItem]
