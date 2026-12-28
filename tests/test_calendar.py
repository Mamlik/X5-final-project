from datetime import date

import httpx
import pytest

from app.calendar import Calendar

pytestmark = pytest.mark.asyncio


async def test_calendar_caches_working_saturday():
    calls = []

    def respond(request):
        calls.append(request.url.path)
        return httpx.Response(200, text="0")

    async with httpx.AsyncClient(
        base_url="http://calendar", transport=httpx.MockTransport(respond)
    ) as client:
        calendar = Calendar(client)
        for _ in range(2):
            assert await calendar.working_day(date(2026, 12, 19)) == (True, False)
    assert calls == ["/20261219"]


async def test_no_retry_on_client_error():
    calls = []

    def respond(request):
        calls.append(request.url.path)
        return httpx.Response(400)

    async with httpx.AsyncClient(
        base_url="http://calendar", transport=httpx.MockTransport(respond)
    ) as client:
        calendar = Calendar(client)
        assert await calendar.working_day(date(2026, 12, 19)) == (False, True)
    assert len(calls) == 1
