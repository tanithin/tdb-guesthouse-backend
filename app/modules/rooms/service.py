from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.modules.guest_houses import service as guest_house_service
from app.modules.rooms import repository
from app.modules.rooms.models import Room
from app.modules.rooms.schemas import RoomCreate, RoomUpdate
from datetime import datetime
from zoneinfo import ZoneInfo

from app.modules.rooms.schemas import (
    AvailabilityRequest,
    AvailabilityResponse,
    RoomResponse,
)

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

async def get_availability(
    db: AsyncSession,
    guest_house_id: UUID,
    request: AvailabilityRequest,
) -> AvailabilityResponse:

    guest_house = await guest_house_service.get(
        db, guest_house_id
    )

    if not guest_house.is_active:
        raise AppException(
            message="Guest house is inactive",
            code="GUEST_HOUSE_INACTIVE",
            status_code=409,
        )

    timezone = ZoneInfo("Asia/Kolkata")

    check_in = datetime.combine(
        request.check_in,
        guest_house.check_in_time,
        tzinfo=timezone,
    )

    check_out = datetime.combine(
        request.check_out,
        guest_house.check_out_time,
        tzinfo=timezone,
    )

    rooms = await repository.get_available_rooms(
        db,
        guest_house_id,
        check_in,
        check_out,
        request.room_type,
    )

    return AvailabilityResponse(
        guest_house_id=guest_house_id,
        check_in=request.check_in,
        check_out=request.check_out,
        available_room_count=len(rooms),
        total_capacity=sum(room.capacity for room in rooms),
        rooms=[
            RoomResponse.model_validate(room)
            for room in rooms
        ],
    )