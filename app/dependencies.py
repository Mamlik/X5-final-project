from typing import Annotated

from fastapi import Depends, Path, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .calendar import Calendar
from .errors import DomainError
from .models import User
from .services.auth import authenticate

bearer = HTTPBearer(auto_error=False)


async def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    if credentials is None:
        raise DomainError("UNAUTHORIZED", "Требуется токен доступа")
    return await authenticate(credentials.credentials)


async def calendar(request: Request) -> Calendar:
    return request.app.state.calendar


async def limit(value: Annotated[int, Query(alias="limit", ge=1)] = 20) -> int:
    return min(value, 100)


CurrentUser = Annotated[User, Depends(current_user)]
CalendarDep = Annotated[Calendar, Depends(calendar)]
Limit = Annotated[int, Depends(limit)]
Offset = Annotated[int, Query(ge=0, le=2**63 - 1)]
Id = Annotated[int, Path(ge=1, le=2**63 - 1)]
