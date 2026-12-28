from uuid import uuid4

import pytest
import pytest_asyncio

from .conftest import assert_error_shape

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def projector(admin):
    response = await admin.post("/equipment", json={"name": f"Проектор {uuid4().hex}"})
    assert response.status_code == 201
    return response.json()


async def test_employee_cannot_create_equipment(alice):
    response = await alice.post("/equipment", json={"name": "Доска"})
    assert response.status_code == 403
    assert_error_shape(response.json(), "FORBIDDEN")


async def test_empty_name_rejected(admin):
    response = await admin.post("/equipment", json={"name": "   "})
    assert response.status_code == 422


async def test_duplicate_equipment_name(admin, projector):
    response = await admin.post("/equipment", json={"name": projector["name"]})
    assert response.status_code == 409
    assert_error_shape(response.json(), "EQUIPMENT_EXISTS")


async def test_employee_cannot_attach_equipment(alice, resource, projector):
    response = await alice.post(
        f"/resources/{resource['id']}/equipment", json={"equipment_id": projector["id"]}
    )
    assert response.status_code == 403


async def test_duplicate_attachment(admin, resource, projector):
    path = f"/resources/{resource['id']}/equipment"
    body = {"equipment_id": projector["id"]}
    first = await admin.post(path, json=body)
    assert first.status_code == 201
    assert first.json() == projector
    duplicate = await admin.post(path, json=body)
    assert duplicate.status_code == 409
    assert_error_shape(duplicate.json(), "ALREADY_ATTACHED")


async def test_filter_rooms(admin, alice, resource, inactive_resource, projector):
    for room in (resource, inactive_resource):
        response = await admin.post(
            f"/resources/{room['id']}/equipment", json={"equipment_id": projector["id"]}
        )
        assert response.status_code == 201
    path = f"/equipment/{projector['id']}/resources"
    page = await alice.get(path, params={"limit": 1})
    assert page.json()["pagination"]["total"] == 2
    active = await alice.get(path, params={"is_active": True})
    assert active.json()["data"] == [resource]


async def test_missing_equipment(admin, resource):
    response = await admin.post(
        f"/resources/{resource['id']}/equipment", json={"equipment_id": 99999999}
    )
    assert response.status_code == 404
    assert_error_shape(response.json(), "NOT_FOUND")
