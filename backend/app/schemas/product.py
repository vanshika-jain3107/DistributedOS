"""Pydantic v2 schemas for Products."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field


class ProductCreate(BaseModel):
    """Payload for creating a product (Admin only)."""

    sku: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=2, max_length=200)
    category: str = Field(..., min_length=2, max_length=100)
    unit_price: Decimal = Field(..., gt=Decimal("0.00"), max_digits=10, decimal_places=2)
    stock_quantity: int = Field(..., ge=0)
    reorder_threshold: int = Field(..., ge=0)


class ProductUpdate(BaseModel):
    """Payload for updating a product (Admin only)."""

    sku: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=2, max_length=200)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    unit_price: Decimal | None = Field(default=None, gt=Decimal("0.00"), max_digits=10, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0)
    reorder_threshold: int | None = Field(default=None, ge=0)


class ProductResponse(BaseModel):
    """Product representation with computed low-stock flag."""

    product_id: int
    sku: str
    name: str
    category: str
    unit_price: Decimal
    stock_quantity: int
    reorder_threshold: int

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def is_low_stock(self) -> bool:
        """Return True when stock is at or below the reorder threshold."""
        return self.stock_quantity <= self.reorder_threshold
