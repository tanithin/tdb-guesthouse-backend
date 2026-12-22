from datetime import datetime, time
from uuid import UUID, uuid4

from sqlalchemy import String, Time, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GuestHouse(Base):
    __tablename__ = "guest_houses"

    id: Mapped[UUID] = mapped_column(
        primary_key=True, default=uuid4
    )

    code: Mapped[str] = mapped_column(
        String(20), unique=True
    )

    name: Mapped[str] = mapped_column(String(150))
    address: Mapped[str] = mapped_column(String(500))

    check_in_time: Mapped[time] = mapped_column(
        Time, default=time(14, 0)
    )

    check_out_time: Mapped[time] = mapped_column(
        Time, default=time(11, 0)
    )

    is_active: Mapped[bool] = mapped_column(
        default=True, server_default="true"
    )

    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now()
    )