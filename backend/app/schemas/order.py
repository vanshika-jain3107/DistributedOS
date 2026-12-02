"""Pydantic v2 schemas for Orders and Order Items."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import OrderStatus


class OrderItemCreate(BaseModel):
    """Line item requested when creating an order (unit_price is server-derived)."""

    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    """Payload for creating a new B2B order."""

    retailer_id: int = Field(..., gt=0)
    items: list[OrderItemCreate] = Field(..., min_length=1)
    confirm_immediately: bool = False


class OrderStatusUpdate(BaseModel):
    """Payload for transitioning an order's lifecycle status."""

    status: OrderStatus


class OrderItemResponse(BaseModel):
    """Line item representation inside an order response."""

    item_id: int
    product_id: int
    product_sku: str | None = None
    product_name: str | None = None
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    """Full order representation with retailer, salesperson, and line items."""

    order_id: int
    retailer_id: int
    retailer_name: str | None = None
    salesperson_id: int
    salesperson_name: str | None = None
    order_date: datetime
    status: OrderStatus
    total_amount: Decimal
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)
