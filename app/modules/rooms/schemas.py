from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.rooms.models import RoomType

from datetime import date
from typing import Self

from pydantic import model_validator

class RoomCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    guest_house_id: UUID
    room_number: str = Field(min_length=1, max_length=20)
    room_type: RoomType
    capacity: int = Field(gt=0)


class RoomUpdate(BaseModel):
    room_type: RoomType | None = None
    capacity: int | None = Field(default=None, gt=0)
    is_active: bool | None = None


class RoomResponse(RoomCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool

class AvailabilityRequest(BaseModel):
    check_in: date
    check_out: date
    room_type: RoomType | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.check_out <= self.check_in:
            raise ValueError(
                "Check-out must be after check-in"
            )

        return self


class AvailabilityResponse(BaseModel):
    guest_house_id: UUID
    check_in: date
    check_out: date
    available_room_count: int
    total_capacity: int
    rooms: list[RoomResponse]