"""Unit tests for Phase 1 authentication routes and RBAC dependencies."""

from datetime import UTC, datetime

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_current_admin, get_current_user
from app.main import app
from app.models.user import User, UserRole


class _FakeQuery:
    def __init__(self, store: list[User]):
        self._store = store
        self._predicate = None

    def filter(self, criterion):
        self._predicate = criterion
        return self

    def first(self):
        if self._predicate is None:
            return self._store[0] if self._store else None

        col_name = self._predicate.left.name
        target = self._predicate.right.value
        for item in self._store:
            if getattr(item, col_name) == target:
                return item
        return None


class _FakeSession:
    def __init__(self, store: list[User]):
        self._store = store

    def query(self, model):
        assert model is User
        return _FakeQuery(self._store)

    def add(self, obj: User):
        if obj.user_id is None:
            obj.user_id = len(self._store) + 1
        if obj.created_at is None:
            obj.created_at = datetime.now(UTC)
        self._store.append(obj)

    def commit(self):
        return None

    def refresh(self, obj: User):
        return None


@pytest.fixture()
def client():
    users_store: list[User] = []

    def override_get_db():
        yield _FakeSession(users_store)

    app.dependency_overrides[get_db] = override_get_db

    # Register a temporary admin-only test route if not already present
    route_paths = {getattr(route, "path", None) for route in app.routes}
    if "/api/auth/_test-admin-only" not in route_paths:
        @app.get("/api/auth/_test-admin-only")
        def _admin_only_probe(admin: User = Depends(get_current_admin)):
            return {"admin_id": admin.user_id, "role": admin.role.value}

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_health_and_docs(client: TestClient):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    docs = client.get("/docs")
    assert docs.status_code == 200


def test_register_login_me_and_rbac(client: TestClient):
    # Register ADMIN
    admin_res = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Admin",
            "email": "admin@distributor.com",
            "password": "StrongPassword123",
            "role": "ADMIN",
        },
    )
    assert admin_res.status_code == 201, admin_res.text
    admin_data = admin_res.json()
    assert admin_data["user"]["role"] == "ADMIN"
    admin_token = admin_data["access_token"]

    # Register SALESPERSON
    rep_res = client.post(
        "/api/auth/register",
        json={
            "name": "Sam Rep",
            "email": "rep@distributor.com",
            "password": "StrongPassword123",
            "role": "SALESPERSON",
        },
    )
    assert rep_res.status_code == 201, rep_res.text
    rep_token = rep_res.json()["access_token"]

    # Duplicate email fails with 400
    dup_res = client.post(
        "/api/auth/register",
        json={
            "name": "Sam Duplicate",
            "email": "rep@distributor.com",
            "password": "StrongPassword123",
            "role": "SALESPERSON",
        },
    )
    assert dup_res.status_code == 400

    # Login works and returns role
    login_res = client.post(
        "/api/auth/login",
        json={"email": "rep@distributor.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["role"] == "SALESPERSON"

    # /api/auth/me requires valid token
    assert client.get("/api/auth/me").status_code == 401
    me_res = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {rep_token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "rep@distributor.com"

    # RBAC: Salesperson blocked from admin-only dependency, Admin allowed
    assert (
        client.get(
            "/api/auth/_test-admin-only",
            headers={"Authorization": f"Bearer {rep_token}"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            "/api/auth/_test-admin-only",
            headers={"Authorization": f"Bearer {admin_token}"},
        ).status_code
        == 200
    )
