import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.main import app
from uuid import UUID
from uuid import uuid4

from app.modules.bookings.models import Booking
from app.modules.bookings.schemas import BookingCreate
from app.modules.bookings.idempotency import (
    generate_request_hash,
)

async def test_idempotency_unique_constraint(
    client, booking_payload
):
    http, _ = client

    first = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
    )

    assert first.status_code == 201

    booking_id = first.json()["data"]["id"]

    generator = app.dependency_overrides[get_db]()
    db = await anext(generator)

    try:
        # Assign a key to the existing booking.
        await db.execute(
            text("""
                UPDATE bookings
                SET idempotency_key = 'test-key'
                WHERE id = CAST(:booking_id AS UUID)
            """),
            {"booking_id": booking_id},
        )

        # Attempt another booking with the same user and key.
        with pytest.raises(IntegrityError) as exc:
            await db.execute(
                text("""
                    INSERT INTO bookings (
                        id,
                        guest_house_id,
                        created_by,
                        check_in,
                        check_out,
                        guest_count,
                        status,
                        idempotency_key
                    )
                    SELECT
                        gen_random_uuid(),
                        guest_house_id,
                        created_by,
                        check_in,
                        check_out,
                        guest_count,
                        status,
                        idempotency_key
                    FROM bookings
                    WHERE id = CAST(:booking_id AS UUID)
                """),
                {"booking_id": booking_id},
            )

        assert exc.value.orig.sqlstate == "23505"

    finally:
        await db.rollback()
        await generator.aclose()


@pytest.mark.parametrize(
    "key",
    ["", "invalid key", "x" * 129],
)
async def test_invalid_idempotency_key(
    client, booking_payload, key
):
    http, _ = client

    response = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
        headers={"Idempotency-Key": key},
    )

    assert response.status_code == 422


async def test_idempotency_key_persistence(
    client, booking_payload
):
    http, _ = client

    response = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
        headers={"Idempotency-Key": "booking-001"},
    )

    assert response.status_code == 201

    booking_id = UUID(response.json()["data"]["id"])

    generator = app.dependency_overrides[get_db]()
    db = await anext(generator)

    try:
        booking = await db.get(Booking, booking_id)

        assert booking is not None
        assert booking.idempotency_key == "booking-001"

        expected_hash = generate_request_hash(
            BookingCreate(**booking_payload)
        )

        assert booking.request_hash == expected_hash

    finally:
        await generator.aclose()

async def test_idempotent_response_replay(
    client, booking_payload
):
    http, _ = client

    headers = {"Idempotency-Key": "replay-test"}

    first = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
        headers=headers,
    )

    second = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json() == second.json()


async def test_idempotency_payload_conflict(
    client, booking_payload
):
    http, _ = client

    headers = {"Idempotency-Key": "conflict-test"}

    first = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
        headers=headers,
    )

    assert first.status_code == 201

    modified_payload = {
        **booking_payload,
        "guest_count": 1,
    }

    second = await http.post(
        "/api/v1/bookings",
        json=modified_payload,
        headers=headers,
    )

    assert second.status_code == 409

    assert (
        second.json()["errors"][0]["code"]
        == "IDEMPOTENCY_KEY_CONFLICT"
    )


async def test_idempotency_different_guest_house(
    client, booking_payload
):
    http, _ = client

    headers = {"Idempotency-Key": "cross-house-test"}

    first = await http.post(
        "/api/v1/bookings",
        json=booking_payload,
        headers=headers,
    )

    assert first.status_code == 201

    modified_payload = {
        **booking_payload,
        "guest_house_id": str(uuid4()),
    }

    second = await http.post(
        "/api/v1/bookings",
        json=modified_payload,
        headers=headers,
    )

    assert second.status_code == 409

    assert (
        second.json()["errors"][0]["code"]
        == "IDEMPOTENCY_KEY_CONFLICT"
    )