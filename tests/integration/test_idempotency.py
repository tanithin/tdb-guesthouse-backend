import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.session import get_db
from app.main import app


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