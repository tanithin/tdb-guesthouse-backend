from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.guest_houses.models import GuestHouse


async def create(
    db: AsyncSession,
    guest_house: GuestHouse,
) -> GuestHouse:
    db.add(guest_house)
    await db.flush()
    return guest_house


async def get_by_id(
    db: AsyncSession,
    guest_house_id: UUID,
) -> GuestHouse | None:
    return await db.get(GuestHouse, guest_house_id)


async def get_all(
    db: AsyncSession,
    active_only: bool = True,
) -> list[GuestHouse]:
    query = select(GuestHouse).order_by(GuestHouse.name)

    if active_only:
        query = query.where(GuestHouse.is_active.is_(True))

    result = await db.scalars(query)
    return list(result.all())


async def get_for_update(
    db: AsyncSession,
    guest_house_id: UUID,
) -> GuestHouse | None:

    query = (
        select(GuestHouse)
        .where(GuestHouse.id == guest_house_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return await db.scalar(query)