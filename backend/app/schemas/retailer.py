"""Pydantic v2 schemas for Retailers."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class RetailerBase(BaseModel):
    """Shared retailer fields."""

    business_name: str = Field(..., min_length=2, max_length=200)
    contact_person: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=5, max_length=30)
    address: str = Field(..., min_length=3)
    assigned_salesperson_id: int | None = None
    credit_limit: Decimal = Field(..., ge=Decimal("0.00"), max_digits=12, decimal_places=2)


class RetailerCreate(RetailerBase):
    """Payload for creating a new retailer (Admin only)."""


class RetailerUpdate(BaseModel):
    """Payload for updating a retailer (Admin only)."""

    business_name: str | None = Field(default=None, min_length=2, max_length=200)
    contact_person: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=5, max_length=30)
    address: str | None = Field(default=None, min_length=3)
    assigned_salesperson_id: int | None = None
    credit_limit: Decimal | None = Field(default=None, ge=Decimal("0.00"), max_digits=12, decimal_places=2)


class RetailerResponse(BaseModel):
    """Retailer representation returned by API endpoints."""

    retailer_id: int
    business_name: str
    contact_person: str
    phone: str
    address: str
    assigned_salesperson_id: int | None
    assigned_salesperson_name: str | None = None
    credit_limit: Decimal
    current_balance: Decimal

    model_config = ConfigDict(from_attributes=True)
