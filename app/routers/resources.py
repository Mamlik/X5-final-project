from datetime import date

from fastapi import APIRouter, Response

from ..dependencies import CurrentUser, Id, Limit, Offset
from ..schemas import Availability, Page, ResourceCreate, ResourceOut
from ..services import bookings, resources

router = APIRouter(prefix="/resources", tags=["resources"])


@router.get("", response_model=Page[ResourceOut])
async def list_resources(
    user: CurrentUser, limit: Limit, offset: Offset = 0, is_active: bool | None = None
):
    return await resources.list_rooms(limit, offset, is_active)


@router.post("", status_code=201, response_model=ResourceOut)
async def create_resource(user: CurrentUser, data: ResourceCreate, response: Response):
    room = await resources.create_room(user, data)
    response.headers["Location"] = f"/api/v1/resources/{room.id}"
    return room


@router.get("/{resource_id}", response_model=ResourceOut)
async def get_resource(user: CurrentUser, resource_id: Id):
    return await resources.get_room(resource_id)


@router.get("/{resource_id}/availability", response_model=Availability)
async def availability(user: CurrentUser, resource_id: Id, date: date):
    return await bookings.availability(resource_id, date)
