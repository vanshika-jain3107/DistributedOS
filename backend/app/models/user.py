"""User ORM model matching the `users` table."""

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    """Supported RBAC user roles."""

    ADMIN = "ADMIN"
    SALESPERSON = "SALESPERSON"


class User(Base):
    """Represents a DistributorOS user (Admin or Salesperson)."""

    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role_enum"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )

    assigned_retailers = relationship("Retailer", back_populates="assigned_salesperson")
    orders = relationship("Order", back_populates="salesperson")
    recorded_payments = relationship("Payment", back_populates="recorded_by_user")
    sales_activities = relationship("SalesActivity", back_populates="salesperson")
