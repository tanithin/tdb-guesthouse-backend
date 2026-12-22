import hashlib
import json

from app.modules.bookings.schemas import BookingCreate


def generate_request_hash(request: BookingCreate) -> str:
    payload = json.dumps(
        request.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()