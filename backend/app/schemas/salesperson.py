"""Pydantic v2 schemas for Salespersons."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class SalespersonResponse(BaseModel):
    """Salesperson summary returned to Admins."""

    user_id: int
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    assigned_retailer_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class SalespersonUpdate(BaseModel):
    """Admin-only update payload for a salesperson."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    is_active: bool | None = None
