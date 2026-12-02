"""Unit tests for Phase 5 Analytics & ML Prediction endpoints."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.models.invoice import Invoice, PaymentStatus
from app.models.order import Order, OrderItem, OrderStatus
from app.models.payment import Payment
from app.models.product import Product
from app.models.retailer import Retailer
from app.models.user import User, UserRole


class _AnalyticsQuery:
    def __init__(self, items: list):
        self._items = list(items)

    def filter(self, *_args):
        return self

    def all(self):
        return self._items

    def scalar(self):
        return Decimal("0.00")


class _AnalyticsDB:
    def __init__(self, retailers, products, orders, order_items, invoices, payments):
        self.retailers = retailers
        self.products = products
        self.orders = orders
        self.order_items = order_items
        self.invoices = invoices
        self.payments = payments

    def query(self, *entities):
        target = entities[0]
        if target is Retailer:
            return _AnalyticsQuery(self.retailers)
        if target is Product:
            return _AnalyticsQuery(self.products)
        if target is Order:
            return _AnalyticsQuery(self.orders)
        if target is OrderItem:
            return _AnalyticsQuery(self.order_items)
        if target is Invoice:
            return _AnalyticsQuery(self.invoices)
        if target is Payment:
            return _AnalyticsQuery(self.payments)
        return _AnalyticsQuery([])


@pytest.fixture()
def analytics_env():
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
        name="Rep User",
        email="rep@distributor.com",
        password_hash="x",
        role=UserRole.SALESPERSON,
        is_active=True,
        created_at=datetime.now(UTC),
    )

    today = date.today()
    now = datetime.now(UTC)

    reliable_ret = Retailer(
        retailer_id=1,
        business_name="Reliable Mart",
        contact_person="A",
        phone="1111111111",
        address="Addr 1",
        assigned_salesperson_id=2,
        credit_limit=Decimal("100000.00"),
        current_balance=Decimal("5000.00"),
    )
    chronic_ret = Retailer(
        retailer_id=2,
        business_name="Chronic Late Mart",
        contact_person="B",
        phone="2222222222",
        address="Addr 2",
        assigned_salesperson_id=2,
        credit_limit=Decimal("50000.00"),
        current_balance=Decimal("45000.00"),
    )

    prod_low = Product(
        product_id=1,
        sku="LOW-SKU",
        name="Fast Moving Oil",
        category="Cooking Oils",
        unit_price=Decimal("150.00"),
        stock_quantity=10,
        reorder_threshold=20,
    )
    prod_ok = Product(
        product_id=2,
        sku="OK-SKU",
        name="Slow Moving Soap",
        category="Personal Care",
        unit_price=Decimal("100.00"),
        stock_quantity=500,
        reorder_threshold=20,
    )

    orders = [
        Order(
            order_id=1,
            retailer_id=1,
            salesperson_id=2,
            order_date=now - timedelta(days=20),
            status=OrderStatus.DELIVERED,
            total_amount=Decimal("5000.00"),
        ),
        Order(
            order_id=2,
            retailer_id=2,
            salesperson_id=2,
            order_date=now - timedelta(days=90),
            status=OrderStatus.DELIVERED,
            total_amount=Decimal("25000.00"),
        ),
        Order(
            order_id=3,
            retailer_id=2,
            salesperson_id=2,
            order_date=now - timedelta(days=70),
            status=OrderStatus.DELIVERED,
            total_amount=Decimal("20000.00"),
        ),
    ]
    order_items = [
        OrderItem(
            item_id=1,
            order_id=1,
            product_id=1,
            quantity=30,
            unit_price=Decimal("150.00"),
            subtotal=Decimal("4500.00"),
        ),
        OrderItem(
            item_id=2,
            order_id=2,
            product_id=2,
            quantity=5,
            unit_price=Decimal("100.00"),
            subtotal=Decimal("500.00"),
        ),
    ]
    invoices = [
        Invoice(
            invoice_id=1,
            order_id=1,
            retailer_id=1,
            invoice_date=today - timedelta(days=20),
            due_date=today + timedelta(days=10),
            total_amount=Decimal("5000.00"),
            paid_amount=Decimal("5000.00"),
            payment_status=PaymentStatus.PAID,
        ),
        Invoice(
            invoice_id=2,
            order_id=2,
            retailer_id=2,
            invoice_date=today - timedelta(days=90),
            due_date=today - timedelta(days=60),
            total_amount=Decimal("25000.00"),
            paid_amount=Decimal("0.00"),
            payment_status=PaymentStatus.OVERDUE,
        ),
        Invoice(
            invoice_id=3,
            order_id=3,
            retailer_id=2,
            invoice_date=today - timedelta(days=70),
            due_date=today - timedelta(days=40),
            total_amount=Decimal("20000.00"),
            paid_amount=Decimal("0.00"),
            payment_status=PaymentStatus.OVERDUE,
        ),
    ]
    payments = [
        Payment(
            payment_id=1,
            invoice_id=1,
            retailer_id=1,
            payment_date=now - timedelta(days=15),
            amount_paid=Decimal("5000.00"),
            payment_mode=SimpleNamespace(value="UPI"),
            recorded_by=2,
        )
    ]

    db = _AnalyticsDB(
        [reliable_ret, chronic_ret],
        [prod_low, prod_ok],
        orders,
        order_items,
        invoices,
        payments,
    )
    state = {"user": rep}

    def override_db():
        yield db

    def override_user():
        return state["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user

    with TestClient(app) as client:
        yield client, state, admin, rep

    app.dependency_overrides.clear()


def test_analytics_admin_rbac_and_predictions(analytics_env):
    client, state, admin, _rep = analytics_env

    # Salesperson blocked from all analytics endpoints
    assert client.get("/api/analytics/summary").status_code == 403
    assert client.get("/api/analytics/payment-risk").status_code == 403
    assert client.get("/api/analytics/demand-forecast").status_code == 403

    # Admin can fetch payment risk predictions
    state["user"] = admin
    risk_res = client.get("/api/analytics/payment-risk")
    assert risk_res.status_code == 200
    risk_data = risk_res.json()
    assert len(risk_data) == 2
    assert risk_data[0]["business_name"] == "Chronic Late Mart"
    assert risk_data[0]["risk_tier"] == "HIGH"
    assert risk_data[0]["risk_score"] > risk_data[1]["risk_score"]

    # Admin can fetch demand forecast
    demand_res = client.get("/api/analytics/demand-forecast")
    assert demand_res.status_code == 200
    demand_data = demand_res.json()
    assert len(demand_data) == 2
    assert demand_data[0]["sku"] == "LOW-SKU"
    assert demand_data[0]["stockout_risk"] == "CRITICAL"
