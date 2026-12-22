import pytest

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.exceptions import AppException
from app.core.exception_handlers import (
    register_exception_handlers,
)


@pytest.fixture
def test_app():
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/validation")
    async def validation(quantity: int):
        return {"quantity": quantity}

    @app.get("/conflict")
    async def conflict():
        raise AppException(
            message="Rooms unavailable",
            code="ROOMS_UNAVAILABLE",
            status_code=409,
        )

    @app.get("/unexpected")
    async def unexpected():
        raise RuntimeError("Sensitive internal error")

    return app


@pytest.mark.parametrize(
    "path,status,code",
    [
        ("/missing", 404, "HTTP_404"),
        ("/validation", 422, "MISSING"),
        ("/conflict", 409, "ROOMS_UNAVAILABLE"),
        ("/unexpected", 500, "INTERNAL_SERVER_ERROR"),
    ],
)
async def test_error_responses(
    test_app, path, status, code
):
    async with AsyncClient(
        transport=ASGITransport(
            app=test_app,
            raise_app_exceptions=False,
        ),
        base_url="http://test",
    ) as client:
        response = await client.get(path)

    body = response.json()

    assert response.status_code == status
    assert body["success"] is False
    assert body["data"] is None
    assert body["errors"][0]["code"] == code
    assert "Sensitive internal error" not in response.text