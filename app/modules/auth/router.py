from fastapi import APIRouter

from app.api.dependencies import CurrentUser, DBSession
from app.core.responses import APIResponse, success_response
from app.modules.auth import service
from app.modules.auth.schemas import (
    LoginRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=APIResponse[TokenResponse],
)
async def login(request: LoginRequest, db: DBSession):
    token = await service.login(db, request)

    return success_response(
        message="Login successful",
        data=token,
    )


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
)
async def me(user: CurrentUser):
    return success_response(
        message="User retrieved successfully",
        data=UserResponse.model_validate(user),
    )