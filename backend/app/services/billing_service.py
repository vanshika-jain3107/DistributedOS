"""Billing, invoicing, atomic payment recording, and overdue aging logic."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.invoice import Invoice, PaymentStatus
from app.models.order import Order, OrderItem, OrderStatus
from app.models.payment import Payment
from app.models.retailer import Retailer
from app.models.user import User, UserRole
from app.schemas.billing import (
    AgingBucketSummary,
    InvoiceCreate,
    InvoiceDetailResponse,
    InvoiceResponse,
    OverdueCollectionsResponse,
    OverdueInvoiceItem,
    PaymentCreate,
    PaymentResponse,
)
from app.schemas.order import OrderItemResponse

AGING_BUCKETS = ("0-30", "31-60", "61-90", "90+")


def _classify_aging_bucket(days_past_due: int) -> str:
    if days_past_due <= 30:
        return "0-30"
    if days_past_due <= 60:
        return "31-60"
    if days_past_due <= 90:
        return "61-90"
    return "90+"


def _to_invoice_response(invoice: Invoice) -> InvoiceResponse:
    total = Decimal(invoice.total_amount)
    paid = Decimal(invoice.paid_amount)
    outstanding = max(Decimal("0.00"), total - paid)
    return InvoiceResponse(
        invoice_id=invoice.invoice_id,
        order_id=invoice.order_id,
        retailer_id=invoice.retailer_id,
        retailer_name=invoice.retailer.business_name if invoice.retailer else None,
        invoice_date=invoice.invoice_date,
        due_date=invoice.due_date,
        total_amount=total,
        paid_amount=paid,
        outstanding_amount=outstanding,
        payment_status=invoice.payment_status,
    )


def _to_payment_response(payment: Payment) -> PaymentResponse:
    return PaymentResponse(
        payment_id=payment.payment_id,
        invoice_id=payment.invoice_id,
        retailer_id=payment.retailer_id,
        retailer_name=payment.retailer.business_name if payment.retailer else None,
        payment_date=payment.payment_date,
        amount_paid=Decimal(payment.amount_paid),
        payment_mode=payment.payment_mode,
        recorded_by=payment.recorded_by,
        recorded_by_name=payment.recorded_by_user.name if payment.recorded_by_user else None,
    )


def build_invoice_for_order(
    order: Order,
    net_days: int = 30,
    explicit_due_date: date | None = None,
) -> Invoice:
    """Instantiate an Invoice ORM object for a confirmed order without committing."""
    today = date.today()
    due_date = explicit_due_date or (today + timedelta(days=net_days))
    return Invoice(
        order_id=order.order_id,
        retailer_id=order.retailer_id,
        invoice_date=today,
        due_date=due_date,
        total_amount=Decimal(order.total_amount),
        paid_amount=Decimal("0.00"),
        payment_status=PaymentStatus.UNPAID,
    )


def list_invoices(
    db: Session,
    current_user: User,
    status_filter: PaymentStatus | None = None,
) -> list[InvoiceResponse]:
    """List invoices (Admin sees all; Salesperson sees assigned retailers only)."""
    query = db.query(Invoice).join(Retailer, Invoice.retailer_id == Retailer.retailer_id).options(
        joinedload(Invoice.retailer),
    )

    if current_user.role == UserRole.SALESPERSON:
        query = query.filter(Retailer.assigned_salesperson_id == current_user.user_id)

    if status_filter is not None:
        query = query.filter(Invoice.payment_status == status_filter)

    invoices = query.order_by(Invoice.invoice_id.desc()).all()
    return [_to_invoice_response(inv) for inv in invoices]


def get_invoice_detail(
    db: Session,
    invoice_id: int,
    current_user: User,
) -> InvoiceDetailResponse:
    """Fetch full invoice details including order line items and payment history."""
    invoice = (
        db.query(Invoice)
        .options(
            joinedload(Invoice.retailer),
            joinedload(Invoice.order).joinedload(Order.items).joinedload(OrderItem.product),
            joinedload(Invoice.payments).joinedload(Payment.recorded_by_user),
            joinedload(Invoice.payments).joinedload(Payment.retailer),
        )
        .filter(Invoice.invoice_id == invoice_id)
        .first()
    )
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found.",
        )

    if (
        current_user.role == UserRole.SALESPERSON
        and (
            invoice.retailer is None
            or invoice.retailer.assigned_salesperson_id != current_user.user_id
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this invoice.",
        )

    base = _to_invoice_response(invoice)
    order_items = []
    if invoice.order is not None:
        order_items = [
            OrderItemResponse(
                item_id=item.item_id,
                product_id=item.product_id,
                product_sku=item.product.sku if item.product else None,
                product_name=item.product.name if item.product else None,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=item.subtotal,
            )
            for item in invoice.order.items
        ]

    payments = [_to_payment_response(p) for p in invoice.payments]

    return InvoiceDetailResponse(
        **base.model_dump(),
        retailer_contact=invoice.retailer.contact_person if invoice.retailer else None,
        retailer_phone=invoice.retailer.phone if invoice.retailer else None,
        retailer_address=invoice.retailer.address if invoice.retailer else None,
        items=order_items,
        payments=payments,
    )


def create_invoice(
    db: Session,
    current_user: User,
    payload: InvoiceCreate,
) -> InvoiceResponse:
    """Create an invoice for a confirmed/dispatched/delivered order with configurable terms."""
    order = (
        db.query(Order)
        .options(joinedload(Order.retailer))
        .filter(Order.order_id == payload.order_id)
        .first()
    )
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    if (
        current_user.role == UserRole.SALESPERSON
        and (
            order.retailer is None
            or order.retailer.assigned_salesperson_id != current_user.user_id
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only generate invoices for your assigned retailers.",
        )

    if order.status not in {OrderStatus.CONFIRMED, OrderStatus.DISPATCHED, OrderStatus.DELIVERED}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invoices can only be generated for CONFIRMED, DISPATCHED, or DELIVERED orders.",
        )

    existing = db.query(Invoice).filter(Invoice.order_id == payload.order_id).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"An invoice already exists for Order #{payload.order_id}.",
        )

    invoice = build_invoice_for_order(
        order,
        net_days=payload.net_days,
        explicit_due_date=payload.due_date,
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    loaded = (
        db.query(Invoice)
        .options(joinedload(Invoice.retailer))
        .filter(Invoice.invoice_id == invoice.invoice_id)
        .first()
    )
    return _to_invoice_response(loaded or invoice)


def delete_invoice(db: Session, invoice_id: int) -> None:
    """Delete an unpaid invoice (Admin only)."""
    invoice = db.query(Invoice).filter(Invoice.invoice_id == invoice_id).first()
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found.",
        )
    if Decimal(invoice.paid_amount) > Decimal("0.00"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete an invoice that already has recorded payments.",
        )
    db.delete(invoice)
    db.commit()


def list_payments(
    db: Session,
    current_user: User,
    invoice_id: int | None = None,
) -> list[PaymentResponse]:
    """List recorded payments (Admin sees all; Salesperson sees assigned retailers)."""
    query = (
        db.query(Payment)
        .join(Retailer, Payment.retailer_id == Retailer.retailer_id)
        .options(joinedload(Payment.retailer), joinedload(Payment.recorded_by_user))
    )

    if current_user.role == UserRole.SALESPERSON:
        query = query.filter(Retailer.assigned_salesperson_id == current_user.user_id)

    if invoice_id is not None:
        query = query.filter(Payment.invoice_id == invoice_id)

    payments = query.order_by(Payment.payment_id.desc()).all()
    return [_to_payment_response(p) for p in payments]


def record_payment(
    db: Session,
    current_user: User,
    payload: PaymentCreate,
) -> PaymentResponse:
    """Record a partial or full payment atomically, updating invoice status and retailer balance."""
    try:
        invoice = (
            db.query(Invoice)
            .filter(Invoice.invoice_id == payload.invoice_id)
            .with_for_update()
            .first()
        )
        if invoice is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invoice not found.",
            )

        retailer = (
            db.query(Retailer)
            .filter(Retailer.retailer_id == invoice.retailer_id)
            .with_for_update()
            .first()
        )
        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Retailer not found.",
            )

        if (
            current_user.role == UserRole.SALESPERSON
            and retailer.assigned_salesperson_id != current_user.user_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only record payments for your assigned retailers.",
            )

        if invoice.payment_status == PaymentStatus.PAID:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invoice is already fully paid.",
            )

        total_amount = Decimal(invoice.total_amount)
        paid_so_far = Decimal(invoice.paid_amount)
        remaining = total_amount - paid_so_far

        if payload.amount_paid > remaining:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Payment amount ₹{payload.amount_paid:.2f} exceeds "
                    f"remaining invoice balance ₹{remaining:.2f}."
                ),
            )

        payment = Payment(
            invoice_id=invoice.invoice_id,
            retailer_id=retailer.retailer_id,
            payment_date=datetime.now(UTC),
            amount_paid=payload.amount_paid,
            payment_mode=payload.payment_mode,
            recorded_by=current_user.user_id,
        )
        db.add(payment)

        new_paid_amount = paid_so_far + payload.amount_paid
        invoice.paid_amount = new_paid_amount
        invoice.payment_status = (
            PaymentStatus.PAID if new_paid_amount >= total_amount else PaymentStatus.PARTIAL
        )

        new_balance = Decimal(retailer.current_balance) - payload.amount_paid
        retailer.current_balance = max(Decimal("0.00"), new_balance)

        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    loaded = (
        db.query(Payment)
        .options(joinedload(Payment.retailer), joinedload(Payment.recorded_by_user))
        .filter(Payment.payment_id == payment.payment_id)
        .first()
    )
    return _to_payment_response(loaded or payment)


def get_overdue_collections(
    db: Session,
    current_user: User,
    as_of_date: date | None = None,
) -> OverdueCollectionsResponse:
    """Flag past-due unpaid/partial invoices and group into aging buckets (0-30, 31-60, 61-90, 90+)."""
    today = as_of_date or date.today()
    query = (
        db.query(Invoice)
        .join(Retailer, Invoice.retailer_id == Retailer.retailer_id)
        .options(joinedload(Invoice.retailer))
        .filter(
            Invoice.due_date < today,
            Invoice.payment_status != PaymentStatus.PAID,
        )
    )

    if current_user.role == UserRole.SALESPERSON:
        query = query.filter(Retailer.assigned_salesperson_id == current_user.user_id)

    overdue_invoices = query.all()

    bucket_totals: dict[str, dict[str, Decimal | int]] = {
        bucket: {"count": 0, "total": Decimal("0.00")} for bucket in AGING_BUCKETS
    }
    items: list[OverdueInvoiceItem] = []

    for inv in overdue_invoices:
        days_past_due = (today - inv.due_date).days
        if days_past_due <= 0:
            continue
        outstanding = max(Decimal("0.00"), Decimal(inv.total_amount) - Decimal(inv.paid_amount))
        bucket = _classify_aging_bucket(days_past_due)

        bucket_totals[bucket]["count"] = int(bucket_totals[bucket]["count"]) + 1
        bucket_totals[bucket]["total"] = Decimal(bucket_totals[bucket]["total"]) + outstanding

        items.append(
            OverdueInvoiceItem(
                invoice_id=inv.invoice_id,
                order_id=inv.order_id,
                retailer_id=inv.retailer_id,
                retailer_name=inv.retailer.business_name if inv.retailer else f"Retailer #{inv.retailer_id}",
                retailer_phone=inv.retailer.phone if inv.retailer else None,
                invoice_date=inv.invoice_date,
                due_date=inv.due_date,
                total_amount=Decimal(inv.total_amount),
                paid_amount=Decimal(inv.paid_amount),
                outstanding_amount=outstanding,
                payment_status=inv.payment_status,
                days_past_due=days_past_due,
                aging_bucket=bucket,
            )
        )

    items.sort(key=lambda item: (item.days_past_due, item.outstanding_amount), reverse=True)

    buckets = [
        AgingBucketSummary(
            bucket=bucket,
            count=int(bucket_totals[bucket]["count"]),
            total_outstanding=Decimal(bucket_totals[bucket]["total"]),
        )
        for bucket in AGING_BUCKETS
    ]
    total_overdue_amount = sum((b.total_outstanding for b in buckets), Decimal("0.00"))

    return OverdueCollectionsResponse(
        total_overdue_amount=total_overdue_amount,
        total_overdue_count=len(items),
        buckets=buckets,
        items=items,
    )
