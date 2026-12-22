from uuid import UUID

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.main import app
from app.modules.bookings.models import Booking, BookingRoom
from sqlalchemy.exc import IntegrityError

from app.modules.bookings import repository

async def test_database_prevents_overlapping_booking(
    client, booking_payload
):
    http, user = client

    response = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
    )

    assert response.status_code == 201

    data = response.json()["data"]

    generator = app.dependency_overrides[get_db]()
    db = await anext(generator)

    try:
        existing = await db.get(
            Booking, UUID(data["id"])
        )

        duplicate = Booking(
            guest_house_id=existing.guest_house_id,
            created_by=user.id,
            check_in=existing.check_in,
            check_out=existing.check_out,
            guest_count=2,
        )

        db.add(duplicate)
        await db.flush()

        db.add(
            BookingRoom(
                booking_id=duplicate.id,
                room_id=UUID(data["room_ids"][0]),
                check_in=existing.check_in,
                check_out=existing.check_out,
                is_active=True,
            )
        )

        with pytest.raises(IntegrityError) as exc:
            await db.flush()

        # PostgreSQL exclusion violation.
        assert exc.value.orig.sqlstate == "23P01"

    finally:
        await db.rollback()
        await generator.aclose()

async def test_booking_conflict_response(
    client, booking_payload, monkeypatch
):
    http, _ = client

    class ExclusionViolation(Exception):
        sqlstate = "23P01"

    async def raise_conflict(*args, **kwargs):
        raise IntegrityError(
            "INSERT INTO booking_rooms",
            {},
            ExclusionViolation(),
        )

    monkeypatch.setattr(
        repository,
        "create",
        raise_conflict,
    )

    response = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
    )

    assert response.status_code == 409

    assert (
        response.json()["errors"][0]["code"]
        == "ROOM_BOOKING_CONFLICT"
    )