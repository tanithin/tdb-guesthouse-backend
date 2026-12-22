import asyncio
from datetime import date, timedelta
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.main import app
from app.db.session import AsyncSessionLocal, engine
from app.api.dependencies import get_current_user
from app.core.security import hash_password

from app.modules.auth.models import User, UserRole
from app.modules.guest_houses.models import GuestHouse
from app.modules.rooms.models import Room, RoomType
from app.modules.bookings.models import Booking, BookingRoom


@pytest.mark.parametrize("room_count", [1, 10, 50, 0])
async def test_concurrent_bookings(room_count):

    user_id = uuid4()
    house_id = uuid4()

    try:
        # Create committed test inventory.
        async with AsyncSessionLocal.begin() as db:
            user = User(
                id=user_id,
                email=f"{user_id}@example.com",
                password_hash=hash_password("test-password"),
                role=UserRole.ONLINE,
                is_active=True,
            )

            house = GuestHouse(
                id=house_id,
                code=house_id.hex[:12].upper(),
                name="Concurrency Test House",
                address="Test Address",
            )

            db.add_all([user, house])
            await db.flush()

            db.add_all([
                Room(
                    guest_house_id=house_id,
                    room_number=str(i + 1),
                    room_type=RoomType.STANDARD,
                    capacity=2,
                )
                for i in range(room_count)
            ])

        # Bypass authentication, not database transactions.
        app.dependency_overrides[get_current_user] = lambda: user

        check_in = date.today() + timedelta(days=10)
        check_out = check_in + timedelta(days=2)

        payload = {
            "guest_house_id": str(house_id),
            "check_in": check_in.isoformat(),
            "check_out": check_out.isoformat(),
            "room_type": "STANDARD",
            "room_count": 1,
            "guest_count": 2,
        }

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:

            # Launch 50 concurrent requests.
            responses = await asyncio.gather(*[
                client.post(
                    "/api/v1/bookings",
                    json=payload,
                )
                for _ in range(50)
            ])

        successful = [
            r for r in responses if r.status_code == 201
        ]

        conflicts = [
            r for r in responses if r.status_code == 409
        ]

        assert len(successful) == room_count
        assert len(conflicts) == 50 - room_count

        # Verify committed database records.
        async with AsyncSessionLocal() as db:
            bookings = (
                await db.scalars(
                    select(Booking).where(
                        Booking.guest_house_id == house_id
                    )
                )
            ).all()

            allocations = (
                await db.scalars(
                    select(BookingRoom.room_id)
                    .join(
                        Booking,
                        Booking.id == BookingRoom.booking_id,
                    )
                    .where(
                        Booking.guest_house_id == house_id,
                        BookingRoom.is_active.is_(True),
                    )
                )
            ).all()

            assert len(bookings) == room_count
            assert len(allocations) == room_count

            # No room must be allocated twice.
            assert len(set(allocations)) == room_count

    finally:
        app.dependency_overrides.pop(get_current_user, None)

        # Remove committed test data in FK dependency order.
        try:
            async with AsyncSessionLocal.begin() as db:
                await db.execute(
                    delete(BookingRoom).where(
                        BookingRoom.booking_id.in_(
                            select(Booking.id).where(
                                Booking.guest_house_id == house_id
                            )
                        )
                    )
                )

                await db.execute(
                    delete(Booking).where(
                        Booking.guest_house_id == house_id
                    )
                )

                await db.execute(
                    delete(Room).where(
                        Room.guest_house_id == house_id
                    )
                )

                await db.execute(
                    delete(GuestHouse).where(
                        GuestHouse.id == house_id
                    )
                )

                await db.execute(
                    delete(User).where(User.id == user_id)
                )

        finally:
            await engine.dispose()