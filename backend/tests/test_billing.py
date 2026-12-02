"""Unit tests for Phase 4 Invoicing, Atomic Payments, and Overdue Aging."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.models.invoice import Invoice, PaymentStatus
from app.models.order import Order, OrderStatus
from app.models.payment import Payment
from app.models.retailer import Retailer
from app.models.user import User, UserRole


class _BillingQuery:
    def __init__(self, items: list):
        self._items = list(items)

    def join(self, *_args, **_kwargs):
        return self

    def options(self, *_args):
        return self

    def with_for_update(self):
        return self

    def filter(self, *criteria):
        for criterion in criteria:
            col = criterion.left.name
            op = criterion.operator.__name__
            val = criterion.right.value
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
            elif op == "lt":
                self._items = [i for i in self._items if getattr(i, col) < val]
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


class _BillingDB:
    def __init__(
        self,
        retailers: list[Retailer],
        orders: list[Order],
        invoices: list[Invoice],
        payments: list[Payment],
    ):
        self.retailers = retailers
        self.orders = orders
        self.invoices = invoices
        self.payments = payments

    def query(self, model):
        if model is Retailer:
            return _BillingQuery(self.retailers)
        if model is Order:
            return _BillingQuery(self.orders)
        if model is Invoice:
            return _BillingQuery(self.invoices)
        if model is Payment:
            return _BillingQuery(self.payments)
        raise AssertionError(f"Unexpected model: {model}")

    def add(self, obj):
        if isinstance(obj, Invoice):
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
            self.payments.append(obj)

    def commit(self):
        return None

    def refresh(self, _obj):
        return None

    def rollback(self):
        return None

    def delete(self, obj):
        if isinstance(obj, Invoice) and obj in self.invoices:
            self.invoices.remove(obj)


@pytest.fixture()
def billing_env():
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
    retailer1 = Retailer(
        retailer_id=1,
        business_name="Alpha Mart",
        contact_person="A. Kumar",
        phone="9999999999",
        address="Sector 1",
        assigned_salesperson_id=rep1.user_id,
        credit_limit=Decimal("50000.00"),
        current_balance=Decimal("1000.00"),
    )
    retailer2 = Retailer(
        retailer_id=2,
        business_name="Beta Mart",
        contact_person="B. Singh",
        phone="8888888888",
        address="Sector 2",
        assigned_salesperson_id=99,
        credit_limit=Decimal("50000.00"),
        current_balance=Decimal("2000.00"),
    )
    order1 = Order(
        order_id=1,
        retailer_id=1,
        salesperson_id=rep1.user_id,
        order_date=datetime.now(UTC),
        status=OrderStatus.CONFIRMED,
        total_amount=Decimal("1000.00"),
        items=[],
    )
    order1.retailer = retailer1

    db = _BillingDB([retailer1, retailer2], [order1], [], [])
    state = {"user": rep1}

    def override_db():
        yield db

    def override_user():
        return state["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, db, state, admin, rep1, retailer1, retailer2

    app.dependency_overrides.clear()


def test_partial_and_full_payment_updates_status_and_balance(billing_env):
    client, db, _state, _admin, _rep1, retailer1, _retailer2 = billing_env

    # Create invoice with Net 15 terms
    inv_res = client.post(
        "/api/invoices",
        json={"order_id": 1, "net_days": 15},
    )
    assert inv_res.status_code == 201
    inv = inv_res.json()
    assert inv["payment_status"] == "UNPAID"
    assert inv["due_date"] == (date.today() + timedelta(days=15)).isoformat()

    # Duplicate invoice blocked with 400
    assert client.post("/api/invoices", json={"order_id": 1, "net_days": 30}).status_code == 400

    # Partial payment: 40% (400.00 of 1000.00) -> PARTIAL and balance drops 1000 -> 600
    pay1 = client.post(
        "/api/payments",
        json={"invoice_id": inv["invoice_id"], "amount_paid": "400.00", "payment_mode": "UPI"},
    )
    assert pay1.status_code == 201
    assert db.invoices[0].payment_status == PaymentStatus.PARTIAL
    assert db.invoices[0].paid_amount == Decimal("400.00")
    assert retailer1.current_balance == Decimal("600.00")

    # Overpayment (> remaining 600.00) rejected with 400
    overpay = client.post(
        "/api/payments",
        json={"invoice_id": inv["invoice_id"], "amount_paid": "700.00", "payment_mode": "CASH"},
    )
    assert overpay.status_code == 400

    # Remaining payment (600.00) -> PAID and balance drops 600 -> 0
    pay2 = client.post(
        "/api/payments",
        json={"invoice_id": inv["invoice_id"], "amount_paid": "600.00", "payment_mode": "CASH"},
    )
    assert pay2.status_code == 201
    assert db.invoices[0].payment_status == PaymentStatus.PAID
    assert retailer1.current_balance == Decimal("0.00")

    # Salesperson cannot delete invoices (403)
    assert client.delete(f"/api/invoices/{inv['invoice_id']}").status_code == 403


def test_overdue_aging_buckets_and_severity_sorting(billing_env):
    client, db, state, admin, _rep1, retailer1, retailer2 = billing_env
    today = date.today()

    # Seed 4 backdated unpaid/partial invoices across all 4 buckets + 1 paid invoice
    samples = [
        (1, retailer1, today - timedelta(days=10), Decimal("500.00"), Decimal("0.00"), PaymentStatus.UNPAID),
        (2, retailer1, today - timedelta(days=45), Decimal("800.00"), Decimal("200.00"), PaymentStatus.PARTIAL),
        (3, retailer2, today - timedelta(days=75), Decimal("1200.00"), Decimal("0.00"), PaymentStatus.UNPAID),
        (4, retailer1, today - timedelta(days=110), Decimal("1500.00"), Decimal("0.00"), PaymentStatus.UNPAID),
        (5, retailer1, today - timedelta(days=50), Decimal("400.00"), Decimal("400.00"), PaymentStatus.PAID),
    ]
    for idx, ret, due, total, paid, p_status in samples:
        inv = Invoice(
            invoice_id=idx,
            order_id=idx,
            retailer_id=ret.retailer_id,
            invoice_date=due - timedelta(days=30),
            due_date=due,
            total_amount=total,
            paid_amount=paid,
            payment_status=p_status,
        )
        inv.retailer = ret
        db.invoices.append(inv)

    # Admin sees all 4 overdue invoices across 4 buckets
    state["user"] = admin
    res = client.get("/api/collections/overdue")
    assert res.status_code == 200
    data = res.json()
    assert data["total_overdue_count"] == 4
    assert Decimal(data["total_overdue_amount"]) == Decimal("3800.00")

    bucket_map = {b["bucket"]: b for b in data["buckets"]}
    assert bucket_map["0-30"]["count"] == 1
    assert Decimal(bucket_map["0-30"]["total_outstanding"]) == Decimal("500.00")
    assert bucket_map["31-60"]["count"] == 1
    assert Decimal(bucket_map["31-60"]["total_outstanding"]) == Decimal("600.00")
    assert bucket_map["61-90"]["count"] == 1
    assert Decimal(bucket_map["61-90"]["total_outstanding"]) == Decimal("1200.00")
    assert bucket_map["90+"]["count"] == 1
    assert Decimal(bucket_map["90+"]["total_outstanding"]) == Decimal("1500.00")

    # Sorted by days_past_due descending (110, 75, 45, 10)
    assert [item["days_past_due"] for item in data["items"]] == [110, 75, 45, 10]
