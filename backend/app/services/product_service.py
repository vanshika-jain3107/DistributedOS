"""Business logic for Products, including low-stock filtering."""

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate


def list_products(
    db: Session,
    search: str | None = None,
    low_stock: bool = False,
) -> list[Product]:
    """List products with optional text search and low-stock filter."""
    query = db.query(Product)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Product.sku.ilike(pattern),
                Product.name.ilike(pattern),
                Product.category.ilike(pattern),
            )
        )

    if low_stock:
        query = query.filter(Product.stock_quantity <= Product.reorder_threshold)

    return query.order_by(Product.product_id.desc()).all()


def get_product(db: Session, product_id: int) -> Product:
    """Fetch a single product by ID."""
    product = db.query(Product).filter(Product.product_id == product_id).first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found.",
        )
    return product


def create_product(db: Session, payload: ProductCreate) -> Product:
    """Create a new product SKU (Admin only)."""
    normalized_sku = payload.sku.strip().upper()
    existing = db.query(Product).filter(Product.sku == normalized_sku).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product with SKU '{normalized_sku}' already exists.",
        )

    product = Product(
        sku=normalized_sku,
        name=payload.name.strip(),
        category=payload.category.strip(),
        unit_price=payload.unit_price,
        stock_quantity=payload.stock_quantity,
        reorder_threshold=payload.reorder_threshold,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(db: Session, product_id: int, payload: ProductUpdate) -> Product:
    """Update product details including unit_price and stock (Admin only)."""
    product = get_product(db, product_id)
    updates = payload.model_dump(exclude_unset=True)

    if "sku" in updates and updates["sku"] is not None:
        normalized_sku = updates["sku"].strip().upper()
        conflict = (
            db.query(Product)
            .filter(Product.sku == normalized_sku, Product.product_id != product_id)
            .first()
        )
        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with SKU '{normalized_sku}' already exists.",
            )
        updates["sku"] = normalized_sku

    for field, value in updates.items():
        if isinstance(value, str) and field != "sku":
            value = value.strip()
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: int) -> None:
    """Delete a product if not referenced by existing order items (Admin only)."""
    product = get_product(db, product_id)
    try:
        db.delete(product)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete product referenced by existing orders.",
        ) from exc
