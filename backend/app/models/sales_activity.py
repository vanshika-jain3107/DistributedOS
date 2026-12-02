"""SalesActivity ORM model matching the `sales_activities` table."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SalesActivity(Base):
    """Represents a salesperson visit/activity log for a retailer."""

    __tablename__ = "sales_activities"

    activity_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    salesperson_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    retailer_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("retailers.retailer_id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    visit_date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(String(100), nullable=False)

    salesperson = relationship("User", back_populates="sales_activities")
    retailer = relationship("Retailer", back_populates="sales_activities")
