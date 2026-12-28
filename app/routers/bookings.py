from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query, Response
from pydantic import AwareDatetime

from ..dependencies import CalendarDep, CurrentUser, Id, Limit, Offset
from ..schemas import BookingCreate, BookingOut, BookingStatus, Page
from ..services import bookings

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("", response_model=Page[BookingOut])
async def list_bookings(
    user: CurrentUser,
    limit: Limit,
    offset: Offset = 0,
    resource_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
    status: BookingStatus | None = None,
    start: Annotated[AwareDatetime | None, Query(alias="from")] = None,
    end: Annotated[AwareDatetime | None, Query(alias="to")] = None,
    sort: str = "starts_at",
):
    return await bookings.list_bookings(
        user.id, resource_id, status, start, end, sort, limit, offset
    )


@router.post("", status_code=201, response_model=BookingOut)
async def create_booking(
    data: BookingCreate,
    user: CurrentUser,
    calendar: CalendarDep,
    key: Annotated[UUID, Header(alias="Idempotency-Key")],
    response: Response,
):
    booking = await bookings.create_booking(user.id, key, data, calendar)
    response.headers["Location"] = f"/api/v1/bookings/{booking.id}"
    return booking


@router.get("/{booking_id}", response_model=BookingOut)
async def get_booking(user: CurrentUser, booking_id: Id):
    return await bookings.get_booking(user.id, booking_id)


@router.post("/{booking_id}/confirm", response_model=BookingOut)
async def confirm_booking(user: CurrentUser, booking_id: Id):
    return await bookings.change_status(user.id, booking_id, "confirmed")


@router.post("/{booking_id}/cancel", response_model=BookingOut)
async def cancel_booking(user: CurrentUser, booking_id: Id):
    return await bookings.change_status(user.id, booking_id, "cancelled")
