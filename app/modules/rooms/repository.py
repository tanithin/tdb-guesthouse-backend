from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.guest_houses.models import GuestHouse
from app.modules.rooms.models import Room, RoomType


async def create(db: AsyncSession, room: Room) -> Room:
    db.add(room)
    await db.flush()
    return room


async def get_by_id(
    db: AsyncSession,
    room_id: UUID,
) -> Room | None:
    return await db.get(Room, room_id)


async def get_all(
    db: AsyncSession,
    guest_house_id: UUID | None = None,
    room_type: RoomType | None = None,
    active_only: bool = True,
) -> list[Room]:

    query = select(Room).order_by(Room.room_number)

    if guest_house_id is not None:
        query = query.where(
            Room.guest_house_id == guest_house_id
        )

    if room_type is not None:
        query = query.where(Room.room_type == room_type)

    if active_only:
        query = query.join(
            GuestHouse,
            GuestHouse.id == Room.guest_house_id,
        ).where(
            Room.is_active.is_(True),
            GuestHouse.is_active.is_(True),
        )

    result = await db.scalars(query)

    return list(result.all())