from datetime import date, timedelta
from uuid import uuid4

import pytest

from app.db.session import get_db
from app.main import app
from app.modules.auth.models import User, UserRole
from app.core.security import hash_password


@pytest.fixture
async def booking_payload(client, inventory):
    _, user = client
    house_id, _ = inventory

    # Persist the mocked authenticated user because
    # bookings.created_by has a foreign key to users.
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


@pytest.mark.parametrize(
    "role", [UserRole.ONLINE, UserRole.COUNTER]
)
async def test_create_booking(client, booking_payload, role):
    http, user = client
    user.role = role

    response = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
    )

    assert response.status_code == 201

    data = response.json()["data"]

    assert data["status"] == "CONFIRMED"
    assert len(data["room_ids"]) == 2
    assert data["guest_count"] == 4

    response = await http.get(
        f"/api/v1/bookings/{data['id']}"
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "field,value,expected",
    [
        ("room_count", 3, 409),
        ("guest_count", 5, 409),
        ("guest_count", 0, 422),
        ("room_count", 0, 422),
        ("check_in", "2020-01-01", 422),
    ],
)
async def test_invalid_booking(
    client, booking_payload, field, value, expected
):
    http, _ = client
    booking_payload[field] = value

    response = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
    )

    assert response.status_code == expected


async def test_sequential_double_booking(
    client, booking_payload
):
    http, _ = client

    first = await http.post(
        "/api/v1/bookings", json=booking_payload
    )

    second = await http.post(
        "/api/v1/bookings", json=booking_payload
    )

    assert first.status_code == 201
    assert second.status_code == 409


async def test_booking_ownership(client, booking_payload):
    http, user = client
    user.role = UserRole.ONLINE

    response = await http.post(
        "/api/v1/bookings", json=booking_payload
    )

    assert response.status_code == 201

    booking_id = response.json()["data"]["id"]

    # Simulate another online user.
    user.id = uuid4()

    response = await http.get(
        f"/api/v1/bookings/{booking_id}"
    )

    assert response.status_code == 404

    response = await http.get("/api/v1/bookings")

    assert response.status_code == 200
    assert response.json()["data"] == []


async def test_auditor_cannot_book(client, booking_payload):
    http, user = client
    user.role = UserRole.AUDITOR

    response = await http.post(
        "/api/v1/bookings", json=booking_payload
    )

    assert response.status_code == 403