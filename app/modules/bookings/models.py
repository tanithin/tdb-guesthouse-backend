from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    String,
    UniqueConstraint,
    column,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import (
    ExcludeConstraint,
    JSONB,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class BookingStatus(StrEnum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class Booking(Base):
    __tablename__ = "bookings"

    __table_args__ = (
        CheckConstraint(
            "check_out > check_in",
            name="ck_booking_date_range",
        ),
        CheckConstraint(
            "guest_count > 0",
            name="ck_booking_guest_count_positive",
        ),
        UniqueConstraint(
            "created_by",
            "idempotency_key",
            name="uq_booking_user_idempotency_key",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
    )

    guest_house_id: Mapped[UUID] = mapped_column(
        ForeignKey("guest_houses.id"),
        index=True,
    )

    created_by: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"),
        index=True,
    )

    check_in: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    check_out: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    guest_count: Mapped[int] = mapped_column()

    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status"),
        default=BookingStatus.CONFIRMED,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    # PR 3: Idempotency fields

    idempotency_key: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    request_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    idempotency_response: Mapped[dict | None] = mapped_column(
        JSONB(none_as_null=True),
        nullable=True,
    )


class BookingRoom(Base):
    __tablename__ = "booking_rooms"

    __table_args__ = (
        CheckConstraint(
            "check_out > check_in",
            name="ck_booking_room_date_range",
        ),
        ExcludeConstraint(
            ("room_id", "="),
            (
                func.tstzrange(
                    column("check_in"),
                    column("check_out"),
                    "[)",
                ),
                "&&",
            ),
            where=text("is_active"),
            using="gist",
            name="ex_booking_room_overlap",
        ),
    )

    booking_id: Mapped[UUID] = mapped_column(
        ForeignKey("bookings.id"),
        primary_key=True,
    )

    room_id: Mapped[UUID] = mapped_column(
        ForeignKey("rooms.id"),
        primary_key=True,
        index=True,
    )

    # PR 2: Double-booking prevention fields

    check_in: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    check_out: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    is_active: Mapped[bool] = mapped_column(
        default=True,
        server_default="true",
    )