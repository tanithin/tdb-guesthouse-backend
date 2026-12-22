from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.session import engine, get_db
from app.main import app
from app.modules.auth.models import User, UserRole


@pytest.fixture
async def client():
    user = User(
        id=uuid4(),
        role=UserRole.COUNTER,
        is_active=True,
    )

    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()

            async with AsyncSession(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            ) as session:

                async def override_db():
                    yield session

                app.dependency_overrides[get_db] = override_db
                app.dependency_overrides[get_current_user] = (
                    lambda: user
                )

                try:
                    async with AsyncClient(
                        transport=ASGITransport(app=app),
                        base_url="http://test",
                    ) as client:
                        yield client, user

                finally:
                    app.dependency_overrides.pop(get_db, None)
                    app.dependency_overrides.pop(
                        get_current_user, None
                    )

            await transaction.rollback()

    finally:
        await engine.dispose()


@pytest.fixture
def payload():
    return {
        "code": uuid4().hex[:12].upper(),
        "name": "Test Guest House",
        "address": "Kochi",
    }


async def test_guest_house_crud(client, payload):
    http, user = client

    response = await http.post(
        "/api/v1/guest-houses", json=payload
    )

    assert response.status_code == 201

    guest_house_id = response.json()["data"]["id"]
    path = f"/api/v1/guest-houses/{guest_house_id}"

    response = await http.get(path)
    assert response.status_code == 200

    response = await http.get("/api/v1/guest-houses")
    assert response.status_code == 200
    assert any(
        item["id"] == guest_house_id
        for item in response.json()["data"]
    )

    response = await http.patch(
        path, json={"name": "Updated Guest House"}
    )

    assert response.status_code == 200
    assert response.json()["data"]["name"] == (
        "Updated Guest House"
    )

    response = await http.patch(
        path, json={"is_active": False}
    )

    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False

    user.role = UserRole.ONLINE

    response = await http.get(path)
    assert response.status_code == 404


async def test_duplicate_code(client, payload):
    http, _ = client

    response = await http.post(
        "/api/v1/guest-houses", json=payload
    )
    assert response.status_code == 201

    response = await http.post(
        "/api/v1/guest-houses", json=payload
    )
    assert response.status_code == 409


async def test_not_found(client):
    http, _ = client

    response = await http.get(
        f"/api/v1/guest-houses/{uuid4()}"
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "role", [UserRole.ONLINE, UserRole.AUDITOR]
)
async def test_forbidden(client, payload, role):
    http, user = client
    user.role = role

    response = await http.post(
        "/api/v1/guest-houses", json=payload
    )

    assert response.status_code == 403