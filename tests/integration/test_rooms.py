from uuid import uuid4

import pytest

from app.modules.auth.models import UserRole


@pytest.fixture
async def payload(client):
    http, _ = client

    response = await http.post(
        "/api/v1/guest-houses",
        json={
            "code": uuid4().hex[:12].upper(),
            "name": "Test Guest House",
            "address": "Kochi",
        },
    )

    assert response.status_code == 201

    return {
        "guest_house_id": response.json()["data"]["id"],
        "room_number": "101",
        "room_type": "STANDARD",
        "capacity": 2,
    }


async def test_room_crud(client, payload):
    http, user = client

    response = await http.post(
        "/api/v1/rooms", json=payload
    )

    assert response.status_code == 201

    room_id = response.json()["data"]["id"]
    path = f"/api/v1/rooms/{room_id}"

    response = await http.get(path)
    assert response.status_code == 200

    response = await http.get(
        "/api/v1/rooms",
        params={
            "guest_house_id": payload["guest_house_id"],
            "room_type": "STANDARD",
        },
    )

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1

    response = await http.patch(
        path, json={"capacity": 4}
    )

    assert response.status_code == 200
    assert response.json()["data"]["capacity"] == 4

    response = await http.patch(
        path, json={"is_active": False}
    )

    assert response.status_code == 200

    user.role = UserRole.ONLINE

    response = await http.get(path)
    assert response.status_code == 404


async def test_duplicate_room(client, payload):
    http, _ = client

    response = await http.post(
        "/api/v1/rooms", json=payload
    )
    assert response.status_code == 201

    response = await http.post(
        "/api/v1/rooms", json=payload
    )
    assert response.status_code == 409


@pytest.mark.parametrize(
    "field,value",
    [
        ("capacity", 0),
        ("capacity", -1),
        ("room_type", "INVALID"),
    ],
)
async def test_invalid_room(client, payload, field, value):
    http, _ = client
    payload[field] = value

    response = await http.post(
        "/api/v1/rooms", json=payload
    )

    assert response.status_code == 422


async def test_invalid_guest_house(client, payload):
    http, _ = client
    payload["guest_house_id"] = str(uuid4())

    response = await http.post(
        "/api/v1/rooms", json=payload
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "role", [UserRole.ONLINE, UserRole.AUDITOR]
)
async def test_forbidden(client, payload, role):
    http, user = client
    user.role = role

    response = await http.post(
        "/api/v1/rooms", json=payload
    )

    assert response.status_code == 403