"""Unit tests for Phase 3 Order Processing & Credit Limit Engine."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.models.invoice import Invoice
from app.models.order import Order, OrderStatus
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.user import User, UserRole


class _InMemoryQuery:
    def __init__(self, store: list, model):
        self._items = list(store)
        self._model = model

    def options(self, *_args):
        return self

    def with_for_update(self):
        return self

    def filter(self, *criteria):
        for criterion in criteria:
            col = criterion.left.name
            op = criterion.operator.__name__
            val = criterion.right.value
            if op == "in_op":
                self._items = [i for i in self._items if getattr(i, col) in val]
            else:
                self._items = [i for i in self._items if getattr(i, col) == val]
        return self

    def order_by(self, *_args):
        return self

    def all(self):
        return self._items

    def first(self):
        return self._items[0] if self._items else None


class _InMemoryDB:
    def __init__(self, retailers: list[Retailer], products: list[Product], orders: list[Order]):
        self.retailers = retailers
        self.products = products
        self.orders = orders
        self.invoices: list[Invoice] = []
        self.committed = False
        self.rolled_back = False

    def query(self, model):
        if model is Retailer:
            return _InMemoryQuery(self.retailers, model)
        if model is Product:
            return _InMemoryQuery(self.products, model)
        if model is Order:
            return _InMemoryQuery(self.orders, model)
        if model is Invoice:
            return _InMemoryQuery(self.invoices, model)
        raise AssertionError(f"Unexpected model: {model}")

    def flush(self):
        return None

    def add(self, obj):
        if isinstance(obj, Order):
            if obj.order_id is None:
                obj.order_id = len(self.orders) + 1
            if obj.order_date is None:
                obj.order_date = datetime.now(UTC)
            for idx, item in enumerate(obj.items, start=1):
                item.item_id = idx
                item.order_id = obj.order_id
            obj.retailer = next(
                (r for r in self.retailers if r.retailer_id == obj.retailer_id), None
            )
            for item in obj.items:
                item.product = next(
                    (p for p in self.products if p.product_id == item.product_id), None
                )
            self.orders.append(obj)
        elif isinstance(obj, Invoice):
            if obj.invoice_id is None:
                obj.invoice_id = len(self.invoices) + 1
            self.invoices.append(obj)

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


@pytest.fixture()
def order_env():
    admin = User(
        user_id=1,
        name="Admin User",
        email="admin@distributor.com",
        password_hash="x",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime.now(UTC),
    )
    rep1 = User(
        user_id=2,
        name="Rep One",
        email="rep1@distributor.com",
        password_hash="x",
        role=UserRole.SALESPERSON,
        is_active=True,
        created_at=datetime.now(UTC),
    )
    retailer = Retailer(
        retailer_id=1,
        business_name="Sunrise Mart",
        contact_person="R. Patel",
        phone="9999999999",
        address="Market Road",
        assigned_salesperson_id=rep1.user_id,
        credit_limit=Decimal("1000.00"),
        current_balance=Decimal("200.00"),
    )
    other_retailer = Retailer(
        retailer_id=2,
        business_name="Other Mart",
        contact_person="S. Verma",
        phone="8888888888",
        address="Station Road",
        assigned_salesperson_id=99,
        credit_limit=Decimal("5000.00"),
        current_balance=Decimal("0.00"),
    )
    product = Product(
        product_id=1,
        sku="OIL-1L",
        name="Cooking Oil 1L",
        category="Grocery",
        unit_price=Decimal("250.00"),
        stock_quantity=20,
        reorder_threshold=5,
    )

    db = _InMemoryDB([retailer, other_retailer], [product], [])
    state = {"user": rep1}

    def override_db():
        yield db

    def override_user():
        return state["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, db, state, admin, rep1, retailer, product

    app.dependency_overrides.clear()


def test_over_credit_limit_and_insufficient_stock_blocked(order_env):
    client, db, _state, _admin, _rep1, retailer, product = order_env

    # Available credit is 1000 - 200 = 800. Ordering 4 x 250 = 1000 must fail with 400.
    over_limit_res = client.post(
        "/api/orders",
        json={
            "retailer_id": retailer.retailer_id,
            "items": [{"product_id": product.product_id, "quantity": 4}],
            "confirm_immediately": True,
        },
    )
    assert over_limit_res.status_code == 400
    assert "Credit limit exceeded" in over_limit_res.json()["detail"]
    assert db.rolled_back is True
    assert product.stock_quantity == 20
    assert retailer.current_balance == Decimal("200.00")

    # Requesting 25 when only 20 in stock must fail with 400.
    over_stock_res = client.post(
        "/api/orders",
        json={
            "retailer_id": retailer.retailer_id,
            "items": [{"product_id": product.product_id, "quantity": 25}],
        },
    )
    assert over_stock_res.status_code == 400
    assert "Insufficient stock" in over_stock_res.json()["detail"]

    # Salesperson cannot place an order for an unassigned retailer (403).
    unassigned_res = client.post(
        "/api/orders",
        json={
            "retailer_id": 2,
            "items": [{"product_id": product.product_id, "quantity": 1}],
        },
    )
    assert unassigned_res.status_code == 403


def test_valid_order_confirmation_and_status_transitions(order_env):
    client, _db, state, admin, _rep1, retailer, product = order_env

    # Create PENDING order: 3 x 250 = 750 (200 + 750 = 950 <= 1000).
    create_res = client.post(
        "/api/orders",
        json={
            "retailer_id": retailer.retailer_id,
            "items": [{"product_id": product.product_id, "quantity": 3}],
            "confirm_immediately": False,
        },
    )
    assert create_res.status_code == 201
    order_data = create_res.json()
    assert order_data["status"] == "PENDING"
    assert Decimal(order_data["total_amount"]) == Decimal("750.00")
    # Pending does not deduct stock or increment balance yet
    assert product.stock_quantity == 20
    assert retailer.current_balance == Decimal("200.00")

    order_id = order_data["order_id"]

    # Invalid jump PENDING -> DELIVERED blocked with 400 (as Admin)
    state["user"] = admin
    bad_jump = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "DELIVERED"},
    )
    assert bad_jump.status_code == 400

    # Confirm order: PENDING -> CONFIRMED deducts stock (20 -> 17) and increments balance (200 -> 950)
    confirm_res = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "CONFIRMED"},
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "CONFIRMED"
    assert product.stock_quantity == 17
    assert retailer.current_balance == Decimal("950.00")

    # Dispatch and Deliver as Admin
    dispatch_res = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "DISPATCHED"},
    )
    assert dispatch_res.status_code == 200
    assert dispatch_res.json()["status"] == "DISPATCHED"

    deliver_res = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "DELIVERED"},
    )
    assert deliver_res.status_code == 200
    assert deliver_res.json()["status"] == "DELIVERED"
