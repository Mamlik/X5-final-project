import asyncio

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from itsdangerous import BadSignature, URLSafeTimedSerializer

from ..config import settings
from ..database import Session
from ..errors import DomainError
from ..models import User
from ..repositories.users import find_user, get_user
from ..schemas import Credentials, Token

signer = URLSafeTimedSerializer(settings.signing_key)
hasher = PasswordHasher()


async def login(data: Credentials) -> Token:
    async with Session() as db:
        user = await find_user(db, data.username)
    if user is None:
        raise DomainError("UNAUTHORIZED", "Неверный логин или пароль")
    try:
        await asyncio.to_thread(hasher.verify, user.password_hash, data.password)
    except VerifyMismatchError:
        raise DomainError("UNAUTHORIZED", "Неверный логин или пароль") from None
    return Token(access_token=signer.dumps(user.id))


async def authenticate(token: str) -> User:
    try:
        user_id = signer.loads(token, max_age=3600)
    except BadSignature:
        raise DomainError("UNAUTHORIZED", "Недействительный токен") from None
    async with Session() as db:
        user = await get_user(db, user_id)
    if user is None:
        raise DomainError("UNAUTHORIZED", "Пользователь не найден")
    return user


def require_admin(user: User):
    if user.role != "admin":
        raise DomainError("FORBIDDEN", "Операция доступна только администратору")
