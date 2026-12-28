from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Equipment, Resource, resource_equipment
from .common import page


async def get_room(db: AsyncSession, resource_id: int):
    return await db.get(Resource, resource_id)


async def add_room(db: AsyncSession, room: Resource):
    db.add(room)
    await db.flush()
    return room


async def get_equipment(db: AsyncSession, equipment_id: int):
    return await db.get(Equipment, equipment_id)


async def list_equipment(db: AsyncSession, limit: int, offset: int):
    return await page(db, select(Equipment).order_by(Equipment.id), limit, offset)


async def rooms(
    db: AsyncSession,
    limit: int,
    offset: int,
    is_active: bool | None,
    equipment_id: int | None,
):
    query = select(Resource).order_by(Resource.id)
    if is_active is not None:
        query = query.where(Resource.is_active == is_active)
    if equipment_id is not None:
        query = query.join(resource_equipment).where(
            resource_equipment.c.equipment_id == equipment_id
        )
    return await page(db, query, limit, offset)


async def add_equipment(db: AsyncSession, name: str):
    query = (
        insert(Equipment)
        .values(name=name)
        .on_conflict_do_nothing()
        .returning(Equipment)
    )
    return await db.scalar(query)


async def link_equipment(db: AsyncSession, resource_id: int, equipment_id: int):
    query = insert(resource_equipment).values(
        resource_id=resource_id, equipment_id=equipment_id
    )
    return await db.scalar(
        query.on_conflict_do_nothing().returning(resource_equipment.c.equipment_id)
    )
