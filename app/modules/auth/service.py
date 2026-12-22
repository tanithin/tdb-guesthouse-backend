from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.exceptions import AppException
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.modules.auth import repository
from app.modules.auth.schemas import (
    LoginRequest,
    TokenResponse,
)

DUMMY_HASH = hash_password("dummy-password-not-for-login")


async def login(
    db: AsyncSession,
    request: LoginRequest,
) -> TokenResponse:

    user = await repository.get_by_email(
        db,
        request.email.strip().lower(),
    )

    password_valid = await run_in_threadpool(
        verify_password,
        request.password,
        user.password_hash if user else DUMMY_HASH,
    )

    if not user or not password_valid or not user.is_active:
        raise AppException(
            message="Invalid credentials",
            code="INVALID_CREDENTIALS",
            status_code=401,
        )

    return TokenResponse(
        access_token=create_access_token(user.id)
    )