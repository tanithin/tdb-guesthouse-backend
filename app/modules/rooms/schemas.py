from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.rooms.models import RoomType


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