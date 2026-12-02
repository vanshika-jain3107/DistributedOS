"""Retailer ORM model matching the `retailers` table."""

from decimal import Decimal

from sqlalchemy import DECIMAL, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Retailer(Base):
    """Represents a B2B retailer customer."""

    __tablename__ = "retailers"

    retailer_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_person: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    assigned_salesperson_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    credit_limit: Mapped[Decimal] = mapped_column(DECIMAL(12, 2), nullable=False)
    current_balance: Mapped[Decimal] = mapped_column(
        DECIMAL(12, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    assigned_salesperson = relationship("User", back_populates="assigned_retailers")
    orders = relationship("Order", back_populates="retailer")
    invoices = relationship("Invoice", back_populates="retailer")
    payments = relationship("Payment", back_populates="retailer")
    sales_activities = relationship("SalesActivity", back_populates="retailer")
