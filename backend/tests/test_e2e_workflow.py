"""End-to-end lifecycle integration test for DistributorOS.

Covers:
Create Retailer -> Create Product -> Over-limit Order Rejection (400) ->
Valid Confirmed Order (stock deduction + balance increment + auto-invoice) ->
Partial Payment -> Final Payment -> RBAC checks.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.payment import Payment
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.user import User, UserRole


class _E2EQuery:
    def __init__(self, store: list):
        self._items = list(store)

    def join(self, *_args, **_kwargs):
        return self

    def options(self, *_args):
        return self

    def with_for_update(self):
        return self

    def filter(self, *criteria):
        for criterion in criteria:
            if not hasattr(criterion, "left"):
                continue
            col = criterion.left.name
            op = criterion.operator.__name__
            val = getattr(criterion.right, "value", None)
            if col == "assigned_salesperson_id":
                self._items = [
                    i
                    for i in self._items
                    if (
                        getattr(i, "retailer", None) is not None
                        and i.retailer.assigned_salesperson_id == val
                    )
                    or getattr(i, "assigned_salesperson_id", None) == val
                ]
            elif op == "in_op":
                self._items = [i for i in self._items if getattr(i, col) in val]
            elif op == "ne":
                self._items = [i for i in self._items if getattr(i, col) != val]
            else:
                self._items = [i for i in self._items if getattr(i, col) == val]
        return self

    def order_by(self, *_args):
        return self

    def all(self):
        return self._items

    def first(self):
        return self._items[0] if self._items else None


class _E2EDB:
    def __init__(self, users: list[User]):
        self.users = users
        self.retailers: list[Retailer] = []
        self.products: list[Product] = []
        self.orders: list[Order] = []
        self.invoices: list[Invoice] = []
        self.payments: list[Payment] = []

    def query(self, model):
        if model is User:
            return _E2EQuery(self.users)
        if model is Retailer:
            return _E2EQuery(self.retailers)
        if model is Product:
            return _E2EQuery(self.products)
        if model is Order:
            return _E2EQuery(self.orders)
        if model is Invoice:
            return _E2EQuery(self.invoices)
        if model is Payment:
            return _E2EQuery(self.payments)
        raise AssertionError(f"Unexpected model: {model}")

    def add(self, obj):
        if isinstance(obj, Retailer):
            obj.retailer_id = len(self.retailers) + 1
            obj.assigned_salesperson = next(
                (u for u in self.users if u.user_id == obj.assigned_salesperson_id), None
            )
            self.retailers.append(obj)
        elif isinstance(obj, Product):
            obj.product_id = len(self.products) + 1
            self.products.append(obj)
        elif isinstance(obj, Order):
            obj.order_id = len(self.orders) + 1
            obj.order_date = obj.order_date or datetime.now(UTC)
            obj.retailer = next(
                (r for r in self.retailers if r.retailer_id == obj.retailer_id), None
            )
            obj.salesperson = next(
                (u for u in self.users if u.user_id == obj.salesperson_id), None
            )
            for idx, item in enumerate(obj.items, start=1):
                item.item_id = idx
                item.order_id = obj.order_id
                item.product = next(
                    (p for p in self.products if p.product_id == item.product_id), None
                )
            self.orders.append(obj)
        elif isinstance(obj, Invoice):
            obj.invoice_id = len(self.invoices) + 1
            obj.retailer = next(
                (r for r in self.retailers if r.retailer_id == obj.retailer_id), None
            )
            obj.order = next((o for o in self.orders if o.order_id == obj.order_id), None)
            obj.payments = []
            self.invoices.append(obj)
        elif isinstance(obj, Payment):
            obj.payment_id = len(self.payments) + 1
            obj.retailer = next(
                (r for r in self.retailers if r.retailer_id == obj.retailer_id), None
            )
            obj.recorded_by_user = next(
                (u for u in self.users if u.user_id == obj.recorded_by), None
            )
            self.payments.append(obj)

    def flush(self):
        return None

    def commit(self):
        return None

    def refresh(self, _obj):
        return None

    def rollback(self):
        return None


@pytest.fixture()
def e2e_env():
    admin = User(
        user_id=1,
        name="Admin User",
        email="admin@distributor.com",
        password_hash="x",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime.now(UTC),
    )
    rep = User(
        user_id=2,
        name="Field Rep",
        email="rep@distributor.com",
        password_hash="x",
        role=UserRole.SALESPERSON,
        is_active=True,
        created_at=datetime.now(UTC),
    )
    db = _E2EDB([admin, rep])
    state = {"user": admin}

    def override_db():
        yield db

    def override_user():
        return state["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, db, state, admin, rep

    app.dependency_overrides.clear()


def test_full_b2b_order_invoice_payment_lifecycle(e2e_env):
    client, db, state, admin, rep = e2e_env

    # 1. Admin creates Retailer (credit_limit = 1000.00) assigned to Field Rep
    state["user"] = admin
    ret_res = client.post(
        "/api/retailers",
        json={
            "business_name": "E2E Kirana Mart",
            "contact_person": "R. Sharma",
            "phone": "9876543210",
            "address": "10 Market Yard",
            "assigned_salesperson_id": rep.user_id,
            "credit_limit": "1000.00",
        },
    )
    assert ret_res.status_code == 201
    retailer_id = ret_res.json()["retailer_id"]

    # 2. Admin creates Product (unit_price = 250.00, stock = 20)
    prod_res = client.post(
        "/api/products",
        json={
            "sku": "E2E-OIL-1L",
            "name": "Refined Oil 1L",
            "category": "Cooking Oils",
            "unit_price": "250.00",
            "stock_quantity": 20,
            "reorder_threshold": 5,
        },
    )
    assert prod_res.status_code == 201
    product_id = prod_res.json()["product_id"]

    # 3. Switch to Salesperson and verify RBAC restrictions
    state["user"] = rep
    assert client.get("/api/analytics/summary").status_code == 403
    assert client.patch(f"/api/retailers/{retailer_id}", json={"credit_limit": "5000.00"}).status_code == 403
    assert client.patch(f"/api/products/{product_id}", json={"unit_price": "10.00"}).status_code == 403

    # 4. Salesperson places oversized order (5 x 250 = 1250 > 1000) -> blocked with 400
    bad_order = client.post(
        "/api/orders",
        json={
            "retailer_id": retailer_id,
            "items": [{"product_id": product_id, "quantity": 5}],
            "confirm_immediately": True,
        },
    )
    assert bad_order.status_code == 400
    assert db.products[0].stock_quantity == 20
    assert db.retailers[0].current_balance == Decimal("0.00")

    # 5. Salesperson places valid confirmed order (4 x 250 = 1000 <= 1000)
    good_order = client.post(
        "/api/orders",
        json={
            "retailer_id": retailer_id,
            "items": [{"product_id": product_id, "quantity": 4}],
            "confirm_immediately": True,
        },
    )
    assert good_order.status_code == 201
    assert good_order.json()["status"] == "CONFIRMED"
    assert db.products[0].stock_quantity == 16
    assert db.retailers[0].current_balance == Decimal("1000.00")

    # 6. Verify auto-generated invoice exists
    inv_list = client.get("/api/invoices")
    assert inv_list.status_code == 200
    assert len(inv_list.json()) == 1
    invoice_id = inv_list.json()[0]["invoice_id"]
    assert inv_list.json()[0]["payment_status"] == "UNPAID"

    # 7. Record 40% partial payment (400.00) -> PARTIAL, balance = 600.00
    pay1 = client.post(
        "/api/payments",
        json={"invoice_id": invoice_id, "amount_paid": "400.00", "payment_mode": "UPI"},
    )
    assert pay1.status_code == 201
    assert db.invoices[0].payment_status.value == "PARTIAL"
    assert db.invoices[0].paid_amount == Decimal("400.00")
    assert db.retailers[0].current_balance == Decimal("600.00")

    # 8. Record remaining payment (600.00) -> PAID, balance = 0.00
    pay2 = client.post(
        "/api/payments",
        json={"invoice_id": invoice_id, "amount_paid": "600.00", "payment_mode": "CASH"},
    )
    assert pay2.status_code == 201
    assert db.invoices[0].payment_status.value == "PAID"
    assert db.retailers[0].current_balance == Decimal("0.00")
