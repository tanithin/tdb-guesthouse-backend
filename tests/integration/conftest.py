from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.session import engine, get_db
from app.main import app
from app.modules.auth.models import User, UserRole
from datetime import date, timedelta


from app.core.security import hash_password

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

            try:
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
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()


@pytest.fixture
async def inventory(client):
    http, _ = client

    response = await http.post(
        "/api/v1/guest-houses",
        json={
            "code": uuid4().hex[:12].upper(),
            "name": "Availability Test",
            "address": "Kochi",
        },
    )

    assert response.status_code == 201
    house_id = response.json()["data"]["id"]

    room_ids = []

    for number, room_type, capacity in [
        ("101", "STANDARD", 2),
        ("102", "STANDARD", 2),
        ("201", "DELUXE", 4),
    ]:
        response = await http.post(
            "/api/v1/rooms",
            json={
                "guest_house_id": house_id,
                "room_number": number,
                "room_type": room_type,
                "capacity": capacity,
            },
        )

        assert response.status_code == 201
        room_ids.append(response.json()["data"]["id"])

    return house_id, room_ids


@pytest.fixture
async def booking_payload(client, inventory):
    _, user = client
    house_id, _ = inventory

    generator = app.dependency_overrides[get_db]()
    db = await anext(generator)

    try:
        db.add(
            User(
                id=user.id,
                email=f"{uuid4()}@example.com",
                password_hash=hash_password("test-password"),
                role=user.role,
            )
        )

        await db.commit()

    finally:
        await generator.aclose()

    check_in = date.today() + timedelta(days=10)
    check_out = check_in + timedelta(days=3)

    return {
        "guest_house_id": house_id,
        "check_in": check_in.isoformat(),
        "check_out": check_out.isoformat(),
        "room_type": "STANDARD",
        "room_count": 2,
        "guest_count": 4,
    }