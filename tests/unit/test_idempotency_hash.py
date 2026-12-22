from uuid import uuid4

from app.modules.bookings.idempotency import (
    generate_request_hash,
)
from app.modules.bookings.schemas import BookingCreate


def test_request_fingerprint():
    payload = {
        "guest_house_id": str(uuid4()),
        "check_in": "2030-01-01",
        "check_out": "2030-01-03",
        "room_type": "STANDARD",
        "room_count": 1,
        "guest_count": 2,
    }

    first = BookingCreate(**payload)

    second = BookingCreate(
        **dict(reversed(list(payload.items())))
    )

    third = BookingCreate(
        **{**payload, "room_count": 2}
    )

    first_hash = generate_request_hash(first)

    assert len(first_hash) == 64
    assert first_hash == generate_request_hash(second)
    assert first_hash != generate_request_hash(third)