from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    CurrentUser,
    DBSession,
    require_roles,
)
from app.core.responses import APIResponse, success_response
from app.modules.auth.models import User, UserRole
from app.modules.rooms import repository, service
from app.modules.rooms.models import RoomType
from app.modules.rooms.schemas import (
    RoomCreate,
    RoomResponse,
    RoomUpdate,
)

router = APIRouter(prefix="/rooms", tags=["Rooms"])

CounterUser = Annotated[
    User, Depends(require_roles(UserRole.COUNTER))
]


@router.post(
    "",
    status_code=201,
    response_model=APIResponse[RoomResponse],
)
async def create(
    request: RoomCreate,
    db: DBSession,
    user: CounterUser,
):
    room = await service.create(db, request)

    return success_response(
        "Room created",
        RoomResponse.model_validate(room),
    )


@router.get(
    "",
    response_model=APIResponse[list[RoomResponse]],
)
async def list_rooms(
    db: DBSession,
    user: CurrentUser,
    guest_house_id: UUID | None = None,
    room_type: RoomType | None = None,
):
    rooms = await repository.get_all(
        db,
        guest_house_id=guest_house_id,
        room_type=room_type,
        active_only=user.role == UserRole.ONLINE,
    )

    return success_response(
        "Rooms retrieved",
        [RoomResponse.model_validate(room) for room in rooms],
    )


@router.get(
    "/{room_id}",
    response_model=APIResponse[RoomResponse],
)
async def get(
    room_id: UUID,
    db: DBSession,
    user: CurrentUser,
):
    room = await service.get(
        db,
        room_id,
        active_only=user.role == UserRole.ONLINE,
    )

    return success_response(
        "Room retrieved",
        RoomResponse.model_validate(room),
    )


@router.patch(
    "/{room_id}",
    response_model=APIResponse[RoomResponse],
)
async def update(
    room_id: UUID,
    request: RoomUpdate,
    db: DBSession,
    user: CounterUser,
):
    room = await service.update(db, room_id, request)

    return success_response(
        "Room updated",
        RoomResponse.model_validate(room),
    )