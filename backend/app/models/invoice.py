"""Invoice ORM model matching the `invoices` table."""

import enum
from datetime import date
from decimal import Decimal

from sqlalchemy import DECIMAL, Date, Enum, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PaymentStatus(str, enum.Enum):
    """Payment states for an invoice."""

    UNPAID = "UNPAID"
    PARTIAL = "PARTIAL"
    PAID = "PAID"
    OVERDUE = "OVERDUE"


class Invoice(Base):
    """Represents an invoice generated for a confirmed order."""

    __tablename__ = "invoices"

    invoice_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("orders.order_id", ondelete="RESTRICT", onupdate="CASCADE"),
        unique=True,
        nullable=False,
    )
    retailer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("retailers.retailer_id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(DECIMAL(12, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(
        DECIMAL(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )
    payment_status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus, name="payment_status_enum"),
        nullable=False,
        default=PaymentStatus.UNPAID,
    )

    order = relationship("Order", back_populates="invoice")
    retailer = relationship("Retailer", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice")
