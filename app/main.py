from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.exception_handlers import (
    register_exception_handlers,
)
from app.core.exceptions import AppException
from app.core.responses import APIResponse, success_response
from app.db.session import engine
from app.api.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title=get_settings().app_name,
    lifespan=lifespan,
)

register_exception_handlers(app)

app.include_router(api_router)

@app.get(
    "/health/live",
    response_model=APIResponse[dict[str, str]],
)
async def liveness():
    return success_response(
        message="Application is healthy",
        data={"status": "healthy"},
    )


@app.get(
    "/health/ready",
    response_model=APIResponse[dict[str, str]],
)
async def readiness():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

    except (SQLAlchemyError, OSError) as exc:
        raise AppException(
            message="Database unavailable",
            code="DATABASE_UNAVAILABLE",
            status_code=503,
        ) from exc

    return success_response(
        message="Application is ready",
        data={"status": "ready"},
    )