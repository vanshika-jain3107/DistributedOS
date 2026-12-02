"""Payment ORM model matching the `payments` table."""

import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DECIMAL, DateTime, Enum, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PaymentMode(str, enum.Enum):
    """Accepted payment methods."""

    CASH = "CASH"
    UPI = "UPI"
    BANK_TRANSFER = "BANK_TRANSFER"
    CHEQUE = "CHEQUE"


class Payment(Base):
    """Represents a payment recorded against an invoice."""

    __tablename__ = "payments"

    payment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("invoices.invoice_id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    retailer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("retailers.retailer_id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    payment_date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    amount_paid: Mapped[Decimal] = mapped_column(DECIMAL(10, 2), nullable=False)
    payment_mode: Mapped[PaymentMode] = mapped_column(
        Enum(PaymentMode, name="payment_mode_enum"),
        nullable=False,
    )
    recorded_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )

    invoice = relationship("Invoice", back_populates="payments")
    retailer = relationship("Retailer", back_populates="payments")
    recorded_by_user = relationship("User", back_populates="recorded_payments")
