"""Atomic order processing, stock validation, and credit limit enforcement."""

from collections import defaultdict
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.invoice import Invoice
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.user import User, UserRole
from app.schemas.order import (
    OrderCreate,
    OrderItemResponse,
    OrderResponse,
    OrderStatusUpdate,
)
from app.services.billing_service import build_invoice_for_order

ALLOWED_STATUS_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.DISPATCHED, OrderStatus.CANCELLED},
    OrderStatus.DISPATCHED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


def _to_order_response(order: Order) -> OrderResponse:
    items = [
        OrderItemResponse(
            item_id=item.item_id,
            product_id=item.product_id,
            product_sku=item.product.sku if item.product else None,
            product_name=item.product.name if item.product else None,
            quantity=item.quantity,
            unit_price=item.unit_price,
            subtotal=item.subtotal,
        )
        for item in order.items
    ]
    return OrderResponse(
        order_id=order.order_id,
        retailer_id=order.retailer_id,
        retailer_name=order.retailer.business_name if order.retailer else None,
        salesperson_id=order.salesperson_id,
        salesperson_name=order.salesperson.name if order.salesperson else None,
        order_date=order.order_date,
        status=order.status,
        total_amount=order.total_amount,
        items=items,
    )


def _load_order(db: Session, order_id: int) -> Order | None:
    return (
        db.query(Order)
        .options(
            joinedload(Order.retailer),
            joinedload(Order.salesperson),
            joinedload(Order.items).joinedload(OrderItem.product),
        )
        .filter(Order.order_id == order_id)
        .first()
    )


def _validate_credit_limit(retailer: Retailer, order_total: Decimal) -> None:
    projected_balance = Decimal(retailer.current_balance) + order_total
    credit_limit = Decimal(retailer.credit_limit)
    if projected_balance > credit_limit:
        available = max(Decimal("0.00"), credit_limit - Decimal(retailer.current_balance))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Credit limit exceeded for '{retailer.business_name}'. "
                f"Order total ₹{order_total:.2f} exceeds available credit ₹{available:.2f} "
                f"(balance ₹{retailer.current_balance:.2f} / limit ₹{credit_limit:.2f})."
            ),
        )


def list_orders(
    db: Session,
    current_user: User,
    status_filter: OrderStatus | None = None,
) -> list[OrderResponse]:
    """List orders (Admin sees all; Salesperson sees only their own orders)."""
    query = db.query(Order).options(
        joinedload(Order.retailer),
        joinedload(Order.salesperson),
        joinedload(Order.items).joinedload(OrderItem.product),
    )

    if current_user.role == UserRole.SALESPERSON:
        query = query.filter(Order.salesperson_id == current_user.user_id)

    if status_filter is not None:
        query = query.filter(Order.status == status_filter)

    orders = query.order_by(Order.order_id.desc()).all()
    return [_to_order_response(order) for order in orders]


def get_order(db: Session, order_id: int, current_user: User) -> OrderResponse:
    """Fetch a single order, enforcing Salesperson ownership."""
    order = _load_order(db, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found.",
        )

    if (
        current_user.role == UserRole.SALESPERSON
        and order.salesperson_id != current_user.user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this order.",
        )

    return _to_order_response(order)


def create_order(db: Session, current_user: User, payload: OrderCreate) -> OrderResponse:
    """Validate stock and credit limit, then create an order (optionally confirming atomically)."""
    try:
        retailer_query = db.query(Retailer).filter(Retailer.retailer_id == payload.retailer_id)
        if payload.confirm_immediately:
            retailer_query = retailer_query.with_for_update()
        retailer = retailer_query.first()

        if retailer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Retailer not found.",
            )

        if (
            current_user.role == UserRole.SALESPERSON
            and retailer.assigned_salesperson_id != current_user.user_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only create orders for your assigned retailers.",
            )

        qty_by_product: dict[int, int] = defaultdict(int)
        for item in payload.items:
            qty_by_product[item.product_id] += item.quantity

        product_ids = sorted(qty_by_product.keys())
        product_query = db.query(Product).filter(Product.product_id.in_(product_ids))
        if payload.confirm_immediately:
            product_query = product_query.with_for_update()
        products = {p.product_id: p for p in product_query.all()}

        missing_ids = [pid for pid in product_ids if pid not in products]
        if missing_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product(s) not found: {missing_ids}",
            )

        order_items: list[OrderItem] = []
        total_amount = Decimal("0.00")

        for product_id, quantity in qty_by_product.items():
            product = products[product_id]
            if product.stock_quantity < quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Insufficient stock for '{product.name}' ({product.sku}): "
                        f"requested {quantity}, available {product.stock_quantity}."
                    ),
                )
            unit_price = Decimal(product.unit_price)
            subtotal = unit_price * quantity
            total_amount += subtotal
            order_items.append(
                OrderItem(
                    product_id=product_id,
                    quantity=quantity,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
            )

        _validate_credit_limit(retailer, total_amount)

        initial_status = (
            OrderStatus.CONFIRMED if payload.confirm_immediately else OrderStatus.PENDING
        )
        order = Order(
            retailer_id=retailer.retailer_id,
            salesperson_id=current_user.user_id,
            status=initial_status,
            total_amount=total_amount,
            items=order_items,
        )
        db.add(order)

        if payload.confirm_immediately:
            for product_id, quantity in qty_by_product.items():
                products[product_id].stock_quantity -= quantity
            retailer.current_balance = Decimal(retailer.current_balance) + total_amount
            db.flush()
            db.add(build_invoice_for_order(order, net_days=30))

        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    loaded = _load_order(db, order.order_id)
    return _to_order_response(loaded or order)


def update_order_status(
    db: Session,
    current_user: User,
    order_id: int,
    payload: OrderStatusUpdate,
) -> OrderResponse:
    """Transition order status atomically, deducting or restoring stock and balance as needed."""
    try:
        order = (
            db.query(Order)
            .options(joinedload(Order.items))
            .filter(Order.order_id == order_id)
            .with_for_update()
            .first()
        )
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Order not found.",
            )

        if current_user.role == UserRole.SALESPERSON:
            if order.salesperson_id != current_user.user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have access to this order.",
                )
            if payload.status in {OrderStatus.DISPATCHED, OrderStatus.DELIVERED}:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only Admins can mark orders as DISPATCHED or DELIVERED.",
                )

        allowed = ALLOWED_STATUS_TRANSITIONS[order.status]
        if payload.status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status transition from {order.status.value} to {payload.status.value}.",
            )

        # PENDING -> CONFIRMED: lock retailer & products, re-validate, deduct stock & increment balance
        if order.status == OrderStatus.PENDING and payload.status == OrderStatus.CONFIRMED:
            retailer = (
                db.query(Retailer)
                .filter(Retailer.retailer_id == order.retailer_id)
                .with_for_update()
                .first()
            )
            if retailer is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Retailer not found.",
                )

            product_ids = sorted({item.product_id for item in order.items})
            products = {
                p.product_id: p
                for p in db.query(Product)
                .filter(Product.product_id.in_(product_ids))
                .with_for_update()
                .all()
            }

            for item in order.items:
                product = products.get(item.product_id)
                if product is None or product.stock_quantity < item.quantity:
                    avail = product.stock_quantity if product else 0
                    name = product.name if product else f"#{item.product_id}"
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for '{name}': requested {item.quantity}, available {avail}.",
                    )

            _validate_credit_limit(retailer, Decimal(order.total_amount))

            for item in order.items:
                products[item.product_id].stock_quantity -= item.quantity
            retailer.current_balance = Decimal(retailer.current_balance) + Decimal(order.total_amount)
            existing_invoice = (
                db.query(Invoice).filter(Invoice.order_id == order.order_id).first()
            )
            if existing_invoice is None:
                db.add(build_invoice_for_order(order, net_days=30))

        # CONFIRMED -> CANCELLED: atomically restore stock & decrement retailer balance
        elif order.status == OrderStatus.CONFIRMED and payload.status == OrderStatus.CANCELLED:
            retailer = (
                db.query(Retailer)
                .filter(Retailer.retailer_id == order.retailer_id)
                .with_for_update()
                .first()
            )
            product_ids = sorted({item.product_id for item in order.items})
            products = {
                p.product_id: p
                for p in db.query(Product)
                .filter(Product.product_id.in_(product_ids))
                .with_for_update()
                .all()
            }

            for item in order.items:
                if item.product_id in products:
                    products[item.product_id].stock_quantity += item.quantity

            if retailer is not None:
                new_balance = Decimal(retailer.current_balance) - Decimal(order.total_amount)
                retailer.current_balance = max(Decimal("0.00"), new_balance)

        order.status = payload.status
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    loaded = _load_order(db, order_id)
    return _to_order_response(loaded or order)
