from datetime import time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GuestHouseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    code: str = Field(
        min_length=2,
        max_length=20,
        pattern=r"^[A-Z0-9]+$",
    )
    name: str = Field(min_length=1, max_length=150)
    address: str = Field(min_length=1, max_length=500)
    check_in_time: time = time(14, 0)
    check_out_time: time = time(11, 0)


class GuestHouseUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(
        default=None, min_length=1, max_length=150
    )
    address: str | None = Field(
        default=None, min_length=1, max_length=500
    )
    check_in_time: time | None = None
    check_out_time: time | None = None
    is_active: bool | None = None


class GuestHouseResponse(GuestHouseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool