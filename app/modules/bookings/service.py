from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.modules.auth.models import User, UserRole
from app.modules.bookings import repository
from app.modules.bookings.models import Booking
from app.modules.bookings.schemas import (
    BookingCreate,
    BookingResponse,
)
from app.modules.guest_houses import service as house_service
from app.modules.rooms import repository as room_repository
from sqlalchemy.exc import IntegrityError

TIMEZONE = ZoneInfo("Asia/Kolkata")


def build_response(
    booking: Booking,
    room_ids: list[UUID],
) -> BookingResponse:

    return BookingResponse(
        id=booking.id,
        guest_house_id=booking.guest_house_id,
        created_by=booking.created_by,
        check_in=booking.check_in,
        check_out=booking.check_out,
        guest_count=booking.guest_count,
        status=booking.status,
        room_ids=room_ids,
        created_at=booking.created_at,
    )


async def create(
    db: AsyncSession,
    request: BookingCreate,
    user: User,
) -> BookingResponse:

    try:
        # Acquire lock before checking room availability.
        guest_house = await house_service.get_for_update(
            db, request.guest_house_id
        )

        if not guest_house.is_active:
            raise AppException(
                message="Guest house is inactive",
                code="GUEST_HOUSE_INACTIVE",
                status_code=409,
            )

        check_in = datetime.combine(
            request.check_in,
            guest_house.check_in_time,
            tzinfo=TIMEZONE,
        )

        check_out = datetime.combine(
            request.check_out,
            guest_house.check_out_time,
            tzinfo=TIMEZONE,
        )

        if check_in <= datetime.now(TIMEZONE):
            raise AppException(
                message="Check-in must be in the future",
                code="INVALID_CHECK_IN",
                status_code=422,
            )

        rooms = await room_repository.get_available_rooms(
            db,
            request.guest_house_id,
            check_in,
            check_out,
            request.room_type,
        )

        if len(rooms) < request.room_count:
            raise AppException(
                message="Insufficient available rooms",
                code="ROOMS_UNAVAILABLE",
                status_code=409,
            )

        selected_rooms = sorted(
            rooms,
            key=lambda room: (
                -room.capacity,
                room.room_number,
            ),
        )[:request.room_count]

        if sum(r.capacity for r in selected_rooms) < request.guest_count:
            raise AppException(
                message="Insufficient guest capacity",
                code="INSUFFICIENT_CAPACITY",
                status_code=409,
            )

        room_ids = [room.id for room in selected_rooms]

        booking = Booking(
            guest_house_id=request.guest_house_id,
            created_by=user.id,
            check_in=check_in,
            check_out=check_out,
            guest_count=request.guest_count,
        )

        await repository.create(db, booking, room_ids)

        result = build_response(booking, room_ids)

        await db.commit()

        return result

    except IntegrityError as exc:
        await db.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23P01":
            raise AppException(
                message="Selected rooms are no longer available",
                code="ROOM_BOOKING_CONFLICT",
                status_code=409,
            ) from exc

        raise

    except Exception:
        await db.rollback()
        raise

async def get(
    db: AsyncSession,
    booking_id: UUID,
    user: User,
) -> BookingResponse:

    booking = await repository.get_by_id(db, booking_id)

    if booking is None or (
        user.role == UserRole.ONLINE
        and booking.created_by != user.id
    ):
        raise AppException(
            message="Booking not found",
            code="BOOKING_NOT_FOUND",
            status_code=404,
        )

    room_ids = await repository.get_room_ids(
        db, booking.id
    )

    return build_response(booking, room_ids)


async def get_all(
    db: AsyncSession,
    user: User,
) -> list[BookingResponse]:

    bookings = await repository.get_all(
        db,
        created_by=(
            user.id
            if user.role == UserRole.ONLINE
            else None
        ),
    )

    return [
        build_response(
            booking,
            await repository.get_room_ids(db, booking.id),
        )
        for booking in bookings
    ]