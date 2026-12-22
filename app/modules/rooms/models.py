from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    Enum,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RoomType(StrEnum):
    STANDARD = "STANDARD"
    DELUXE = "DELUXE"


class Room(Base):
    __tablename__ = "rooms"

    __table_args__ = (
        UniqueConstraint(
            "guest_house_id",
            "room_number",
            name="uq_guest_house_room_number",
        ),
        CheckConstraint(
            "capacity > 0",
            name="ck_room_capacity_positive",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4
    )

    guest_house_id: Mapped[UUID] = mapped_column(
        ForeignKey("guest_houses.id", ondelete="RESTRICT"),
    )

    room_number: Mapped[str] = mapped_column(String(20))

    room_type: Mapped[RoomType] = mapped_column(
        Enum(RoomType, name="room_type")
    )

    capacity: Mapped[int]

    is_active: Mapped[bool] = mapped_column(
        default=True, server_default="true"
    )