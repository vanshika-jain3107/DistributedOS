"""Products API router."""

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.models.user import User
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.services import product_service

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=list[ProductResponse])
def list_products(
    search: str | None = Query(default=None, description="Search by SKU, name, or category"),
    low_stock: bool = Query(default=False, description="Only return products at or below reorder threshold"),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> list[ProductResponse]:
    """List products with optional search and low-stock filtering."""
    products = product_service.list_products(db, search=search, low_stock=low_stock)
    return [ProductResponse.model_validate(item) for item in products]


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> ProductResponse:
    """Get a single product by ID."""
    product = product_service.get_product(db, product_id)
    return ProductResponse.model_validate(product)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> ProductResponse:
    """Create a new product SKU (Admin only)."""
    product = product_service.create_product(db, payload)
    return ProductResponse.model_validate(product)


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> ProductResponse:
    """Update product details including unit_price (Admin only)."""
    product = product_service.update_product(db, product_id, payload)
    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
) -> Response:
    """Delete a product (Admin only)."""
    product_service.delete_product(db, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
