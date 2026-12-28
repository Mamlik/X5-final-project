from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Booking, User
from .common import page

ACTIVE = ("pending", "confirmed")
PENDING_TTL = timedelta(minutes=15)


async def get_booking(db: AsyncSession, booking_id: int, lock: bool):
    return await db.get(Booking, booking_id, with_for_update=lock)


async def add_booking(db: AsyncSession, booking: Booking):
    db.add(booking)
    await db.flush()


async def by_key(db: AsyncSession, user_id: int, key: UUID):
    return await db.scalar(
        select(Booking).where(
            Booking.user_id == user_id,
            Booking.idempotency_key == key,
        )
    )


async def lock_user(db: AsyncSession, user_id: int):
    await db.execute(select(User.id).where(User.id == user_id).with_for_update())


async def active_count(db: AsyncSession, user_id: int) -> int:
    return await db.scalar(
        select(func.count())
        .select_from(Booking)
        .where(
            Booking.user_id == user_id,
            Booking.status.in_(ACTIVE),
            Booking.ends_at > func.now(),
        )
    )


def overlapping(resource_id: int, start: datetime, end: datetime):
    return select(Booking).where(
        Booking.resource_id == resource_id,
        Booking.status.in_(ACTIVE),
        Booking.starts_at < end,
        Booking.ends_at > start,
    )


async def occupied(db: AsyncSession, resource_id: int, start: datetime, end: datetime):
    return await db.scalar(select(overlapping(resource_id, start, end).exists()))


async def intervals(db: AsyncSession, resource_id: int, start: datetime, end: datetime):
    query = overlapping(resource_id, start, end).order_by(Booking.starts_at)
    return await db.execute(query.with_only_columns(Booking.starts_at, Booking.ends_at))


async def list_for_user(
    db: AsyncSession,
    user_id: int,
    resource_id: int | None,
    status: str | None,
    start: datetime | None,
    end: datetime | None,
    sort: str,
    limit: int,
    offset: int,
):
    query = select(Booking).where(Booking.user_id == user_id)
    if resource_id is not None:
        query = query.where(Booking.resource_id == resource_id)
    if status is not None:
        query = query.where(Booking.status == status)
    if start is not None:
        query = query.where(Booking.starts_at >= start)
    if end is not None:
        query = query.where(Booking.starts_at < end)
    column = (
        Booking.starts_at
        if sort.removeprefix("-") == "starts_at"
        else Booking.created_at
    )
    if sort.startswith("-"):
        column = column.desc()
    return await page(db, query.order_by(column, Booking.id), limit, offset)


async def expire_pending(db: AsyncSession):
    await db.execute(
        update(Booking)
        .where(
            Booking.status == "pending",
            Booking.created_at <= func.now() - PENDING_TTL,
        )
        .values(status="cancelled")
    )
