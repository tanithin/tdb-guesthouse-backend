from httpx import ASGITransport, AsyncClient

from app.main import app
from app.db.session import engine


async def test_liveness():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "message": "Application is healthy",
        "data": {"status": "healthy"},
        "errors": [],
    }


async def test_readiness():
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            response = await client.get("/health/ready")

        assert response.status_code == 200
        assert response.json()["success"] is True
        assert response.json()["data"]["status"] == "ready"

    finally:
        await engine.dispose()