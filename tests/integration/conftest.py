from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.db.session import engine, get_db
from app.main import app
from app.modules.auth.models import User, UserRole


@pytest.fixture
async def client():
    user = User(
        id=uuid4(),
        role=UserRole.COUNTER,
        is_active=True,
    )

    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()

            try:
                async with AsyncSession(
                    bind=connection,
                    expire_on_commit=False,
                    join_transaction_mode="create_savepoint",
                ) as session:

                    async def override_db():
                        yield session

                    app.dependency_overrides[get_db] = override_db
                    app.dependency_overrides[get_current_user] = (
                        lambda: user
                    )

                    try:
                        async with AsyncClient(
                            transport=ASGITransport(app=app),
                            base_url="http://test",
                        ) as client:
                            yield client, user
                    finally:
                        app.dependency_overrides.pop(get_db, None)
                        app.dependency_overrides.pop(
                            get_current_user, None
                        )
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()