from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.auth import repository
from app.modules.auth.models import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)

DBSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DBSession,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> User:

    if credentials is None:
        raise AppException(
            message="Authentication required",
            code="AUTHENTICATION_REQUIRED",
            status_code=401,
        )

    user_id = decode_access_token(credentials.credentials)

    user = await repository.get_by_id(db, user_id)

    if not user or not user.is_active:
        raise AppException(
            message="Invalid or inactive account",
            code="INVALID_ACCOUNT",
            status_code=401,
        )

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole):

    async def check_role(user: CurrentUser) -> User:
        if user.role not in roles:
            raise AppException(
                message="Permission denied",
                code="FORBIDDEN",
                status_code=403,
            )

        return user

    return check_role