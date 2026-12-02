"""Unit tests for Phase 2 Master Data endpoints and RBAC enforcement."""

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.models.user import User, UserRole
from app.services import activity_service, product_service, retailer_service, salesperson_service


def _make_user(user_id: int, role: UserRole, name: str, email: str) -> User:
    return User(
        user_id=user_id,
        name=name,
        email=email,
        password_hash="hashed",
        role=role,
        is_active=True,
        created_at=datetime.now(UTC),
    )


@pytest.fixture()
def admin_user() -> User:
    return _make_user(1, UserRole.ADMIN, "Admin User", "admin@distributor.com")


@pytest.fixture()
def salesperson_1() -> User:
    return _make_user(2, UserRole.SALESPERSON, "Rep One", "rep1@distributor.com")


@pytest.fixture()
def salesperson_2() -> User:
    return _make_user(3, UserRole.SALESPERSON, "Rep Two", "rep2@distributor.com")


@pytest.fixture()
def client_as(admin_user: User, salesperson_1: User):
    state = {"user": admin_user}

    def override_user():
        return state["user"]

    def override_db():
        yield object()

    app.dependency_overrides[get_current_user] = override_user
    app.dependency_overrides[get_db] = override_db

    with TestClient(app) as test_client:
        yield test_client, state, admin_user, salesperson_1

    app.dependency_overrides.clear()


def test_salesperson_blocked_from_admin_mutations(client_as):
    client, state, _admin, rep1 = client_as
    state["user"] = rep1

    # Salesperson cannot create or edit retailers (credit_limit)
    assert (
        client.post(
            "/api/retailers",
            json={
                "business_name": "Acme Mart",
                "contact_person": "John",
                "phone": "9999999999",
                "address": "123 Main St",
                "credit_limit": "50000.00",
            },
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/retailers/1",
            json={"credit_limit": "999999.00"},
        ).status_code
        == 403
    )

    # Salesperson cannot create or alter product prices
    assert (
        client.post(
            "/api/products",
            json={
                "sku": "SKU-001",
                "name": "Widget",
                "category": "Hardware",
                "unit_price": "120.00",
                "stock_quantity": 50,
                "reorder_threshold": 10,
            },
        ).status_code
        == 403
    )
    assert (
        client.patch(
            "/api/products/1",
            json={"unit_price": "1.00"},
        ).status_code
        == 403
    )

    # Salesperson cannot access /api/salespersons
    assert client.get("/api/salespersons").status_code == 403


def test_retailer_ownership_and_low_stock_filter(client_as, monkeypatch, salesperson_2: User):
    client, state, admin, rep1 = client_as

    retailer_for_rep1 = SimpleNamespace(
        retailer_id=10,
        business_name="Alpha Store",
        contact_person="A. Kumar",
        phone="9876543210",
        address="Sector 1",
        assigned_salesperson_id=rep1.user_id,
        assigned_salesperson=rep1,
        credit_limit=Decimal("25000.00"),
        current_balance=Decimal("5000.00"),
    )
    retailer_for_rep2 = SimpleNamespace(
        retailer_id=11,
        business_name="Beta Store",
        contact_person="B. Singh",
        phone="9876543211",
        address="Sector 2",
        assigned_salesperson_id=salesperson_2.user_id,
        assigned_salesperson=salesperson_2,
        credit_limit=Decimal("30000.00"),
        current_balance=Decimal("0.00"),
    )

    class _RetailerQuery:
        def __init__(self, items):
            self._items = list(items)

        def options(self, *_args):
            return self

        def filter(self, criterion):
            col = criterion.left.name
            val = criterion.right.value
            self._items = [item for item in self._items if getattr(item, col) == val]
            return self

        def order_by(self, *_args):
            return self

        def all(self):
            return self._items

        def first(self):
            return self._items[0] if self._items else None

    class _RetailerDB:
        def query(self, _model):
            return _RetailerQuery([retailer_for_rep1, retailer_for_rep2])

    # Salesperson 1 only sees retailer 10
    rep1_list = retailer_service.list_retailers(_RetailerDB(), rep1)
    assert [r.retailer_id for r in rep1_list] == [10]

    # Admin sees both retailers
    admin_list = retailer_service.list_retailers(_RetailerDB(), admin)
    assert [r.retailer_id for r in admin_list] == [10, 11]

    # Salesperson 1 gets 403 on retailer 11
    with pytest.raises(Exception) as exc_info:
        retailer_service.get_retailer(_RetailerDB(), 11, rep1)
    assert getattr(exc_info.value, "status_code", None) == 403

    # Product low-stock computed flag and filter
    products = [
        SimpleNamespace(
            product_id=1,
            sku="SKU-1",
            name="Oil 1L",
            category="Grocery",
            unit_price=Decimal("150.00"),
            stock_quantity=5,
            reorder_threshold=10,
        ),
        SimpleNamespace(
            product_id=2,
            sku="SKU-2",
            name="Rice 5kg",
            category="Grocery",
            unit_price=Decimal("450.00"),
            stock_quantity=50,
            reorder_threshold=10,
        ),
    ]

    monkeypatch.setattr(
        product_service,
        "list_products",
        lambda _db, search=None, low_stock=False: [
            p for p in products if (not low_stock or p.stock_quantity <= p.reorder_threshold)
        ],
    )

    state["user"] = admin
    low_res = client.get("/api/products?low_stock=true")
    assert low_res.status_code == 200
    low_data = low_res.json()
    assert len(low_data) == 1
    assert low_data[0]["sku"] == "SKU-1"
    assert low_data[0]["is_low_stock"] is True

    # Salespersons list works for Admin
    monkeypatch.setattr(salesperson_service, "list_salespersons", lambda _db: [])
    assert client.get("/api/salespersons").status_code == 200

    # Activity logging endpoint works for Salesperson
    monkeypatch.setattr(
        activity_service,
        "create_activity",
        lambda _db, user, payload: {
            "activity_id": 1,
            "salesperson_id": user.user_id,
            "salesperson_name": user.name,
            "retailer_id": payload.retailer_id,
            "retailer_name": "Alpha Store",
            "visit_date": datetime.now(UTC),
            "notes": payload.notes,
            "outcome": payload.outcome,
        },
    )
    state["user"] = rep1
    act_res = client.post(
        "/api/activities",
        json={"retailer_id": 10, "notes": "Discussed restock", "outcome": "Order Placed"},
    )
    assert act_res.status_code == 201
    assert act_res.json()["outcome"] == "Order Placed"
