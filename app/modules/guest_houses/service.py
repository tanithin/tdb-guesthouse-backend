from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.modules.guest_houses import repository
from app.modules.guest_houses.models import GuestHouse
from app.modules.guest_houses.schemas import (
    GuestHouseCreate,
    GuestHouseUpdate,
)


async def create(
    db: AsyncSession,
    request: GuestHouseCreate,
) -> GuestHouse:
    guest_house = GuestHouse(**request.model_dump())

    try:
        await repository.create(db, guest_house)
        await db.commit()

    except IntegrityError as exc:
        await db.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise AppException(
                message="Guest house code already exists",
                code="DUPLICATE_GUEST_HOUSE_CODE",
                status_code=409,
                field="code",
            ) from exc

        raise

    return guest_house


async def get(
    db: AsyncSession,
    guest_house_id: UUID,
) -> GuestHouse:
    guest_house = await repository.get_by_id(
        db, guest_house_id
    )

    if guest_house is None:
        raise AppException(
            message="Guest house not found",
            code="GUEST_HOUSE_NOT_FOUND",
            status_code=404,
        )

    return guest_house


async def update(
    db: AsyncSession,
    guest_house_id: UUID,
    request: GuestHouseUpdate,
) -> GuestHouse:
    guest_house = await get(db, guest_house_id)

    changes = request.model_dump(exclude_unset=True)

    for field, value in changes.items():
        if value is None:
            raise AppException(
                message=f"{field} cannot be null",
                code="INVALID_FIELD",
                status_code=422,
                field=field,
            )

        setattr(guest_house, field, value)

    await db.commit()

    return guest_house


async def get_for_update(
    db: AsyncSession,
    guest_house_id: UUID,
) -> GuestHouse:

    guest_house = await repository.get_for_update(
        db, guest_house_id
    )

    if guest_house is None:
        raise AppException(
            message="Guest house not found",
            code="GUEST_HOUSE_NOT_FOUND",
            status_code=404,
        )

    return guest_house