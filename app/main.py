from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title=get_settings().app_name,
    lifespan=lifespan,
)


@app.get("/health/live")
async def liveness():
    return {"status": "healthy"}


@app.get("/health/ready")
async def readiness():
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

    return {"status": "ready"}