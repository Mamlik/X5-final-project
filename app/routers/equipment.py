from fastapi import APIRouter

from ..dependencies import CurrentUser, Id, Limit, Offset
from ..schemas import EquipmentCreate, EquipmentLink, EquipmentOut, Page, ResourceOut
from ..services import resources

router = APIRouter(tags=["equipment"])


@router.post("/equipment", status_code=201, response_model=EquipmentOut)
async def create_equipment(user: CurrentUser, data: EquipmentCreate):
    return await resources.create_equipment(user, data)


@router.get("/equipment", response_model=Page[EquipmentOut])
async def list_equipment(user: CurrentUser, limit: Limit, offset: Offset = 0):
    return await resources.list_equipment(limit, offset)


@router.post(
    "/resources/{resource_id}/equipment", status_code=201, response_model=EquipmentOut
)
async def attach_equipment(user: CurrentUser, resource_id: Id, data: EquipmentLink):
    return await resources.attach_equipment(user, resource_id, data.equipment_id)


@router.get("/equipment/{equipment_id}/resources", response_model=Page[ResourceOut])
async def rooms_with_equipment(
    user: CurrentUser,
    equipment_id: Id,
    limit: Limit,
    offset: Offset = 0,
    is_active: bool | None = None,
):
    return await resources.list_rooms(limit, offset, is_active, equipment_id)
