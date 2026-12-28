"""Общие функции из комплекта лежат в tests/conftest.py."""

import pytest
import pytest_asyncio

from ..conftest import MSK, assert_error_shape, idem, next_working_day, slot

__all__ = ["MSK", "assert_error_shape", "idem", "next_working_day", "slot"]


@pytest_asyncio.fixture
async def alice(alice):
    # После теста освобождаем только созданные в нём брони, иначе исчерпаем лимит.
    created = set()

    async def remember(response):
        if response.status_code == 201 and response.request.url.path.endswith(
            "/bookings"
        ):
            await response.aread()
            created.add(response.json()["id"])

    alice.event_hooks["response"].append(remember)
    yield alice
    for booking_id in created:
        result = await alice.post(f"/bookings/{booking_id}/cancel")
        assert result.status_code in (200, 409)


@pytest.fixture
def booking_payload(booking_payload, request):
    # Сбой календаря проверяется на дате, для которой ещё нет успешного ответа в кеше.
    if "calendar" in request.fixturenames:
        return slot(booking_payload["resource_id"], day=next_working_day(30))
    return booking_payload
