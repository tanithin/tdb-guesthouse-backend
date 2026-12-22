from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.guest_houses.router import (
    router as guest_house_router,
)
from app.modules.rooms.router import router as room_router
from app.modules.bookings.router import router as booking_router
api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)

api_router.include_router(guest_house_router)
api_router.include_router(room_router)
api_router.include_router(booking_router)