from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bookings.models import Booking, BookingRoom


async def create(
    db: AsyncSession,
    booking: Booking,
    room_ids: list[UUID],
) -> Booking:

    db.add(booking)
    await db.flush()

    db.add_all([
        BookingRoom(
            booking_id=booking.id,
            room_id=room_id,
            check_in=booking.check_in,
            check_out=booking.check_out,
            is_active=True,
        )
        for room_id in room_ids
    ])

    await db.flush()

    return booking


async def get_by_id(
    db: AsyncSession,
    booking_id: UUID,
) -> Booking | None:
    return await db.get(Booking, booking_id)


async def get_room_ids(
    db: AsyncSession,
    booking_id: UUID,
) -> list[UUID]:

    result = await db.scalars(
        select(BookingRoom.room_id)
        .where(BookingRoom.booking_id == booking_id)
        .order_by(BookingRoom.room_id)
    )

    return list(result.all())


async def get_all(
    db: AsyncSession,
    created_by: UUID | None = None,
) -> list[Booking]:

    query = select(Booking).order_by(
        Booking.created_at.desc()
    )

    if created_by is not None:
        query = query.where(
            Booking.created_by == created_by
        )

    result = await db.scalars(query)

    return list(result.all())