from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.dependencies import get_current_user, require_roles
from app.core.exception_handlers import register_exception_handlers
from app.core.security import hash_password
from app.main import app
from app.modules.auth import repository
from app.modules.auth.models import User, UserRole


@pytest.fixture
def user():
    return User(
        id=uuid4(),
        email="online@example.com",
        password_hash=hash_password("test-password"),
        role=UserRole.ONLINE,
        is_active=True,
    )


@pytest.fixture
async def client(user, monkeypatch):

    async def get_by_email(db, email):
        return user if email == user.email else None

    async def get_by_id(db, user_id):
        return user if user_id == user.id else None

    monkeypatch.setattr(
        repository, "get_by_email", get_by_email
    )
    monkeypatch.setattr(
        repository, "get_by_id", get_by_id
    )

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client


async def test_login_and_current_user(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "online@example.com",
            "password": "test-password",
        },
    )

    assert response.status_code == 200

    token = response.json()["data"]["access_token"]

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["data"]["role"] == "ONLINE"
    assert "password_hash" not in response.json()["data"]


async def test_invalid_password(client):
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "online@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


async def test_missing_token(client):
    response = await client.get("/api/v1/auth/me")

    assert response.status_code == 401


async def test_invalid_token(client):
    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "role,expected_status",
    [
        (UserRole.ONLINE, 403),
        (UserRole.COUNTER, 403),
        (UserRole.AUDITOR, 200),
    ],
)
async def test_role_permissions(user, role, expected_status):
    test_app = FastAPI()
    register_exception_handlers(test_app)

    user.role = role

    test_app.dependency_overrides[get_current_user] = (
        lambda: user
    )

    @test_app.get("/audit")
    async def audit(
        current_user=Depends(require_roles(UserRole.AUDITOR)),
    ):
        return {"allowed": True}

    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://test",
    ) as client:
        response = await client.get("/audit")

    assert response.status_code == expected_status