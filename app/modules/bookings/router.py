from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import DBSession, require_roles
from app.core.responses import APIResponse, success_response
from app.modules.auth.models import User, UserRole
from app.modules.bookings import service
from app.modules.bookings.schemas import (
    BookingCreate,
    BookingResponse,
)

from fastapi import Header

router = APIRouter(
    prefix="/bookings",
    tags=["Bookings"],
)

BookingUser = Annotated[
    User,
    Depends(require_roles(
        UserRole.ONLINE,
        UserRole.COUNTER,
    )),
]


@router.post(
    "",
    status_code=201,
    response_model=APIResponse[BookingResponse],
)
async def create_booking(
    request: BookingCreate,
    db: DBSession,
    user: BookingUser,
    idempotency_key: Annotated[
        str | None,
        Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
            pattern=r"^[a-zA-Z0-9._:-]+$",
        ),
    ] = None,
):
    result = await service.create(
        db,
        request,
        user,
        idempotency_key=idempotency_key,
    )

    return success_response(
        "Booking created",
        result,
    )

@router.get(
    "",
    response_model=APIResponse[list[BookingResponse]],
)
async def list_bookings(
    db: DBSession,
    user: BookingUser,
):
    result = await service.get_all(db, user)

    return success_response(
        "Bookings retrieved",
        result,
    )


@router.get(
    "/{booking_id}",
    response_model=APIResponse[BookingResponse],
)
async def get(
    booking_id: UUID,
    db: DBSession,
    user: BookingUser,
):
    result = await service.get(db, booking_id, user)

    return success_response(
        "Booking retrieved",
        result,
    )