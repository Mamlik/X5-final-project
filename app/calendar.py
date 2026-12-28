import asyncio
import random
from collections import defaultdict
from datetime import date

import httpx


class Calendar:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self.days: dict[date, bool] = {}
        self.locks = defaultdict(asyncio.Lock)

    async def working_day(self, day: date) -> tuple[bool, bool]:
        """Возвращает признак рабочего дня и признак применения запасного правила."""
        async with self.locks[day]:
            if day in self.days:
                return self.days[day], False

            for attempt in range(3):
                if attempt:
                    await asyncio.sleep(
                        0.2 * 2 ** (attempt - 1) + random.uniform(0, 0.1)
                    )
                try:
                    response = await self.client.get(day.strftime("%Y%m%d"))
                except (
                    httpx.TimeoutException,
                    httpx.NetworkError,
                    httpx.RemoteProtocolError,
                ):
                    continue
                if response.is_server_error:
                    continue
                value = response.text.strip()
                if response.is_success and value in ("0", "1"):
                    self.days[day] = value == "0"
                    return self.days[day], False
                break

            return day.weekday() < 5, True
