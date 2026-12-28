from sqlalchemy.ext.asyncio import AsyncSession

from ..database import Session
from ..errors import DomainError
from ..models import Resource, User
from ..repositories import resources as repo
from ..schemas import EquipmentCreate, EquipmentOut, Page, ResourceCreate, ResourceOut
from .auth import require_admin


async def find_room(db: AsyncSession, resource_id: int) -> Resource:
    room = await repo.get_room(db, resource_id)
    if room is None:
        raise DomainError("NOT_FOUND", "Переговорная не найдена")
    return room


async def get_room(resource_id: int):
    async with Session() as db:
        return await find_room(db, resource_id)


async def create_room(user: User, data: ResourceCreate):
    require_admin(user)
    async with Session.begin() as db:
        return await repo.add_room(db, Resource(**data.model_dump()))


async def list_rooms(
    limit: int, offset: int, is_active: bool | None, equipment_id: int | None = None
):
    async with Session() as db:
        if equipment_id is not None and not await repo.get_equipment(db, equipment_id):
            raise DomainError("NOT_FOUND", "Оборудование не найдено")
        data, pagination = await repo.rooms(db, limit, offset, is_active, equipment_id)
        return Page[ResourceOut](data=data, pagination=pagination)


async def list_equipment(limit: int, offset: int):
    async with Session() as db:
        data, pagination = await repo.list_equipment(db, limit, offset)
        return Page[EquipmentOut](data=data, pagination=pagination)


async def create_equipment(user: User, data: EquipmentCreate):
    require_admin(user)
    async with Session.begin() as db:
        item = await repo.add_equipment(db, data.name)
        if item is None:
            raise DomainError("EQUIPMENT_EXISTS", "Такой вид оборудования уже есть")
        return item


async def attach_equipment(user: User, resource_id: int, equipment_id: int):
    require_admin(user)
    async with Session.begin() as db:
        await find_room(db, resource_id)
        item = await repo.get_equipment(db, equipment_id)
        if item is None:
            raise DomainError("NOT_FOUND", "Оборудование не найдено")
        if not await repo.link_equipment(db, resource_id, equipment_id):
            raise DomainError(
                "ALREADY_ATTACHED", "В комнате уже есть такое оборудование"
            )
        return item
