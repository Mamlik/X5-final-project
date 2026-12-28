from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import User


async def find_user(db: AsyncSession, username: str):
    return await db.scalar(select(User).where(User.username == username))


async def get_user(db: AsyncSession, user_id: int):
    return await db.get(User, user_id)
