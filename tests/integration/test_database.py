import pytest
from sqlalchemy import text

from app.db.session import AsyncSessionLocal, engine


@pytest.mark.asyncio
async def test_database_connection():
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text("SELECT 1")
            )

            assert result.scalar_one() == 1
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_migration_applied():
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text("SELECT version_num FROM alembic_version")
            )

            assert result.scalar_one()
    finally:
        await engine.dispose()