from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import (
    CurrentUser,
    DBSession,
    require_roles,
)
from app.core.exceptions import AppException
from app.core.responses import APIResponse, success_response
from app.modules.auth.models import User, UserRole
from app.modules.guest_houses import repository, service
from app.modules.guest_houses.schemas import (
    GuestHouseCreate,
    GuestHouseResponse,
    GuestHouseUpdate,
)
from fastapi import Query

from app.modules.rooms import service as room_service
from app.modules.rooms.schemas import (
    AvailabilityRequest,
    AvailabilityResponse,
)

router = APIRouter(
    prefix="/guest-houses",
    tags=["Guest Houses"],
)

CounterUser = Annotated[
    User, Depends(require_roles(UserRole.COUNTER))
]


@router.post(
    "",
    status_code=201,
    response_model=APIResponse[GuestHouseResponse],
)
async def create(
    request: GuestHouseCreate,
    db: DBSession,
    user: CounterUser,
):
    result = await service.create(db, request)

    return success_response(
        "Guest house created",
        GuestHouseResponse.model_validate(result),
    )


@router.get(
    "",
    response_model=APIResponse[list[GuestHouseResponse]],
)
async def list_guest_houses(
    db: DBSession,
    user: CurrentUser,
):
    results = await repository.get_all(
        db,
        active_only=user.role == UserRole.ONLINE,
    )

    return success_response(
        "Guest houses retrieved",
        [
            GuestHouseResponse.model_validate(item)
            for item in results
        ],
    )


@router.get(
    "/{guest_house_id}",
    response_model=APIResponse[GuestHouseResponse],
)
async def get(
    guest_house_id: UUID,
    db: DBSession,
    user: CurrentUser,
):
    result = await service.get(db, guest_house_id)

    if not result.is_active and user.role == UserRole.ONLINE:
        raise AppException(
            message="Guest house not found",
            code="GUEST_HOUSE_NOT_FOUND",
            status_code=404,
        )

    return success_response(
        "Guest house retrieved",
        GuestHouseResponse.model_validate(result),
    )


@router.patch(
    "/{guest_house_id}",
    response_model=APIResponse[GuestHouseResponse],
)
async def update(
    guest_house_id: UUID,
    request: GuestHouseUpdate,
    db: DBSession,
    user: CounterUser,
):
    result = await service.update(
        db, guest_house_id, request
    )

    return success_response(
        "Guest house updated",
        GuestHouseResponse.model_validate(result),
    )

@router.get(
    "/{guest_house_id}/availability",
    response_model=APIResponse[AvailabilityResponse],
)
async def availability(
    guest_house_id: UUID,
    db: DBSession,
    user: CurrentUser,
    request: Annotated[AvailabilityRequest, Query()],
):
    result = await room_service.get_availability(
        db, guest_house_id, request
    )

    return success_response(
        "Availability retrieved",
        result,
    )