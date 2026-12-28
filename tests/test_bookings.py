import asyncio

import pytest
import pytest_asyncio

from .conftest import idem, slot

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def meeting(alice, booking_payload):
    key = idem()
    created = await alice.post("/bookings", json=booking_payload, headers=key)
    assert created.status_code == 201
    yield created.json(), key
    await alice.post(f"/bookings/{created.json()['id']}/cancel")


async def test_other_user_cannot_read_or_confirm(bob, meeting):
    booking, _ = meeting
    path = f"/bookings/{booking['id']}"
    assert (await bob.get(path)).status_code == 403
    assert (await bob.post(path + "/confirm")).status_code == 403
    listing = await bob.get("/bookings", params={"resource_id": booking["resource_id"]})
    assert listing.json()["data"] == []


async def test_replay_after_confirmation(alice, meeting, booking_payload):
    original, key = meeting
    path = f"/bookings/{original['id']}"
    assert (await alice.post(path + "/confirm")).status_code == 200
    replay = await alice.post("/bookings", json=booking_payload, headers=key)
    assert replay.status_code == 201
    assert replay.json() == original
    assert (await alice.get(path)).json()["status"] == "confirmed"


async def test_key_scoped_to_user(bob, meeting):
    original, key = meeting
    response = await bob.post(
        "/bookings", json=slot(original["resource_id"], hour=12), headers=key
    )
    assert response.status_code == 201
    other = response.json()
    await bob.post(f"/bookings/{other['id']}/cancel")
    assert other["user_id"] != original["user_id"]


async def test_two_users_compete_for_room(alice, bob, booking_payload):
    clients = [alice, bob]
    results = await asyncio.gather(
        *(
            client.post("/bookings", json=booking_payload, headers=idem())
            for client in clients
        )
    )
    for client, response in zip(clients, results, strict=True):
        if response.status_code == 201:
            await client.post(f"/bookings/{response.json()['id']}/cancel")
    assert sorted(response.status_code for response in results) == [201, 409]


async def test_concurrent_retries(alice, booking_payload):
    key = idem()
    results = await asyncio.gather(
        *(alice.post("/bookings", json=booking_payload, headers=key) for _ in range(3))
    )
    assert all(r.status_code == 201 for r in results)
    ids = {r.json()["id"] for r in results}
    for booking_id in ids:
        await alice.post(f"/bookings/{booking_id}/cancel")
    assert len(ids) == 1
