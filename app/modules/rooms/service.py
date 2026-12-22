from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.modules.guest_houses import service as guest_house_service
from app.modules.rooms import repository
from app.modules.rooms.models import Room
from app.modules.rooms.schemas import RoomCreate, RoomUpdate


async def create(
    db: AsyncSession,
    request: RoomCreate,
) -> Room:

    guest_house = await guest_house_service.get(
        db, request.guest_house_id
    )

    if not guest_house.is_active:
        raise AppException(
            message="Guest house is inactive",
            code="GUEST_HOUSE_INACTIVE",
            status_code=409,
        )

    room = Room(**request.model_dump())

    try:
        await repository.create(db, room)
        await db.commit()

    except IntegrityError as exc:
        await db.rollback()

        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise AppException(
                message="Room number already exists",
                code="DUPLICATE_ROOM_NUMBER",
                status_code=409,
                field="room_number",
            ) from exc

        raise

    return room


async def get(
    db: AsyncSession,
    room_id: UUID,
    active_only: bool = False,
) -> Room:

    room = await repository.get_by_id(db, room_id)

    if room is not None and active_only:
        guest_house = await guest_house_service.get(
            db, room.guest_house_id
        )

        if not room.is_active or not guest_house.is_active:
            room = None

    if room is None:
        raise AppException(
            message="Room not found",
            code="ROOM_NOT_FOUND",
            status_code=404,
        )

    return room


async def update(
    db: AsyncSession,
    room_id: UUID,
    request: RoomUpdate,
) -> Room:

    room = await get(db, room_id)

    for field, value in request.model_dump(
        exclude_unset=True
    ).items():

        if value is None:
            raise AppException(
                message=f"{field} cannot be null",
                code="INVALID_FIELD",
                status_code=422,
                field=field,
            )

        setattr(room, field, value)

    await db.commit()

    return room