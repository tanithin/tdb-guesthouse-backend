from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.main import app
from app.modules.auth.models import User, UserRole
from app.modules.bookings.models import (
    Booking,
    BookingRoom,
    BookingStatus,
)
from app.core.security import hash_password



async def test_available_rooms(client, inventory):
    http, _ = client
    house_id, _ = inventory

    response = await http.get(
        f"/api/v1/guest-houses/{house_id}/availability",
        params={
            "check_in": "2030-01-10",
            "check_out": "2030-01-13",
        },
    )

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["available_room_count"] == 3
    assert data["total_capacity"] == 8


async def test_room_type_filter(client, inventory):
    http, _ = client
    house_id, _ = inventory

    response = await http.get(
        f"/api/v1/guest-houses/{house_id}/availability",
        params={
            "check_in": "2030-01-10",
            "check_out": "2030-01-13",
            "room_type": "STANDARD",
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["available_room_count"] == 2


async def test_invalid_dates(client, inventory):
    http, _ = client
    house_id, _ = inventory

    response = await http.get(
        f"/api/v1/guest-houses/{house_id}/availability",
        params={
            "check_in": "2030-01-13",
            "check_out": "2030-01-10",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "status,check_in,check_out,expected",
    [
        ("CONFIRMED", "2030-01-11", "2030-01-12", 2),
        ("CONFIRMED", "2030-01-13", "2030-01-14", 3),
        ("CONFIRMED", "2030-01-09", "2030-01-10", 3),
        ("CANCELLED", "2030-01-11", "2030-01-12", 3),
        ("REJECTED", "2030-01-11", "2030-01-12", 3),
    ],
)
async def test_booking_overlap(
    client, inventory, status, check_in, check_out, expected
):
    from uuid import UUID

    http, _ = client
    house_id, room_ids = inventory

    # Reuse the transaction-isolated test session.
    dependency = app.dependency_overrides[get_db]
    generator = dependency()
    db: AsyncSession = await anext(generator)

    try:
        user = User(
            email=f"{uuid4()}@example.com",
            password_hash=hash_password("test-password"),
            role=UserRole.ONLINE,
        )

        db.add(user)
        await db.flush()

        timezone = ZoneInfo("Asia/Kolkata")

        booking = Booking(
            guest_house_id=UUID(house_id),
            created_by=user.id,
            check_in=datetime(
                2030, 1, 10, 14, tzinfo=timezone
            ),
            check_out=datetime(
                2030, 1, 13, 11, tzinfo=timezone
            ),
            guest_count=2,
            status=BookingStatus(status),
        )

        db.add(booking)
        await db.flush()

        db.add(
            BookingRoom(
                booking_id=booking.id,
                room_id=UUID(room_ids[0]),
                check_in=booking.check_in,
                check_out=booking.check_out,
                is_active=(
                    booking.status == BookingStatus.CONFIRMED
                ),
            )
        )

        await db.commit()

        response = await http.get(
            f"/api/v1/guest-houses/{house_id}/availability",
            params={
                "check_in": check_in,
                "check_out": check_out,
            },
        )

        assert response.status_code == 200
        assert (
            response.json()["data"]["available_room_count"]
            == expected
        )

    finally:
        await generator.aclose()