from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..schemas import Pagination


async def page(db: AsyncSession, query, limit: int, offset: int):
    total = await db.scalar(
        select(func.count()).select_from(query.order_by(None).subquery())
    )
    data = (await db.scalars(query.limit(limit).offset(offset))).all()
    return data, Pagination(
        total=total, limit=limit, offset=offset, has_more=offset + limit < total
    )
