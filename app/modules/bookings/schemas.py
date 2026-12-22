from datetime import date, datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.modules.bookings.models import BookingStatus
from app.modules.rooms.models import RoomType


class BookingCreate(BaseModel):
    guest_house_id: UUID
    check_in: date
    check_out: date
    room_type: RoomType
    room_count: int = Field(gt=0)
    guest_count: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.check_out <= self.check_in:
            raise ValueError(
                "Check-out must be after check-in"
            )

        return self


class BookingResponse(BaseModel):
    id: UUID
    guest_house_id: UUID
    created_by: UUID
    check_in: datetime
    check_out: datetime
    guest_count: int
    status: BookingStatus
    room_ids: list[UUID]
    created_at: datetime