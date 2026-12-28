from datetime import UTC, date, datetime, time, timedelta, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..calendar import Calendar
from ..database import Session
from ..errors import DomainError
from ..models import Booking
from ..repositories import bookings as repo
from ..schemas import Availability, BookingCreate, BookingOut, BookingStatus, Page, Slot
from .resources import find_room

MSK = timezone(timedelta(hours=3))


def validate_time(data: BookingCreate):
    start = data.starts_at.astimezone(MSK)
    duration = data.ends_at - data.starts_at
    if start <= datetime.now(MSK):
        raise DomainError("VALIDATION_ERROR", "Выберите время в будущем", "starts_at")
    if start.minute % 15 or start.second or start.microsecond:
        raise DomainError(
            "VALIDATION_ERROR", "Начало должно быть кратно 15 минутам", "starts_at"
        )
    if not timedelta(minutes=15) <= duration <= timedelta(hours=8):
        raise DomainError(
            "VALIDATION_ERROR", "Длительность от 15 минут до 8 часов", "ends_at"
        )


def original_response(booking: Booking, data: BookingCreate) -> BookingOut:
    original = BookingCreate.model_validate(booking, from_attributes=True)
    if original != data:
        raise DomainError(
            "IDEMPOTENCY_MISMATCH", "Ключ уже использован для другого запроса"
        )
    response = BookingOut.model_validate(booking)
    return response.model_copy(update={"status": "pending"})


async def check_calendar(calendar: Calendar, data: BookingCreate) -> bool:
    first = data.starts_at.astimezone(MSK).date()
    last = (data.ends_at.astimezone(MSK) - timedelta(microseconds=1)).date()
    stale = False
    days = [first] if first == last else [first, last]
    for day in days:
        working, fallback = await calendar.working_day(day)
        if not working:
            raise DomainError("NON_WORKING_DAY", "Выбран нерабочий день", "starts_at")
        stale = stale or fallback
    return stale


async def create_booking(
    user_id: int, key: UUID, data: BookingCreate, calendar: Calendar
):
    async with Session() as db:
        previous = await repo.by_key(db, user_id, key)
        if previous:
            return original_response(previous, data)
        room = await find_room(db, data.resource_id)
        if not room.is_active:
            raise DomainError("RESOURCE_INACTIVE", "Переговорная неактивна")

    validate_time(data)
    stale = await check_calendar(calendar, data)
    try:
        async with Session.begin() as db:
            # Пока ждали календарь, другой запрос мог создать эту же бронь.
            await repo.lock_user(db, user_id)
            previous = await repo.by_key(db, user_id, key)
            if previous:
                return original_response(previous, data)
            await repo.expire_pending(db)
            if await repo.occupied(db, data.resource_id, data.starts_at, data.ends_at):
                raise DomainError("SLOT_TAKEN", "Это время уже занято")
            if await repo.active_count(db, user_id) >= 5:
                raise DomainError(
                    "BOOKING_LIMIT_REACHED", "Уже есть пять активных броней"
                )
            booking = Booking(
                **data.model_dump(),
                user_id=user_id,
                idempotency_key=key,
                calendar_data_stale=stale,
            )
            await repo.add_booking(db, booking)
        return BookingOut.model_validate(booking)
    except IntegrityError as error:
        # Два разных сотрудника могут одновременно пройти проверку свободного времени.
        if getattr(error.orig, "sqlstate", None) == "23P01":
            raise DomainError("SLOT_TAKEN", "Это время уже занято") from error
        raise


async def owned_booking(
    db: AsyncSession, user_id: int, booking_id: int, lock: bool = False
):
    booking = await repo.get_booking(db, booking_id, lock)
    if booking is None:
        raise DomainError("NOT_FOUND", "Бронь не найдена")
    if booking.user_id != user_id:
        raise DomainError("FORBIDDEN", "Операция доступна только владельцу брони")
    return booking


async def get_booking(user_id: int, booking_id: int):
    async with Session() as db:
        return await owned_booking(db, user_id, booking_id)


async def change_status(user_id: int, booking_id: int, status: BookingStatus):
    async with Session.begin() as db:
        booking = await owned_booking(db, user_id, booking_id, lock=True)
        allowed = {
            "pending": ("confirmed", "cancelled"),
            "confirmed": ("cancelled",),
            "cancelled": (),
        }
        if status not in allowed[booking.status]:
            raise DomainError("INVALID_STATE", "Недопустимый переход статуса")
        if (
            booking.status == "pending"
            and datetime.now(UTC) >= booking.created_at + repo.PENDING_TTL
        ):
            raise DomainError("INVALID_STATE", "Время подтверждения истекло")
        booking.status = status
        return booking


async def list_bookings(
    user_id: int,
    resource_id: int | None,
    status: BookingStatus | None,
    start: datetime | None,
    end: datetime | None,
    sort: str,
    limit: int,
    offset: int,
):
    if sort not in ("starts_at", "-starts_at", "created_at", "-created_at"):
        raise DomainError("INVALID_REQUEST", "Недопустимое поле сортировки")
    async with Session() as db:
        data, pagination = await repo.list_for_user(
            db, user_id, resource_id, status, start, end, sort, limit, offset
        )
        return Page[BookingOut](data=data, pagination=pagination)


async def availability(resource_id: int, day: date):
    start = datetime.combine(day, time.min, tzinfo=MSK)
    end = start + timedelta(days=1)
    slots = []
    async with Session() as db:
        room = await find_room(db, resource_id)
        if room.is_active:
            cursor = start
            for left, right in await repo.intervals(db, resource_id, start, end):
                if cursor < left:
                    slots.append(Slot(starts_at=cursor, ends_at=left.astimezone(MSK)))
                cursor = right.astimezone(MSK)
            if cursor < end:
                slots.append(Slot(starts_at=cursor, ends_at=end))
    return Availability(resource_id=resource_id, date=day, slots=slots)


async def expire_bookings():
    async with Session.begin() as db:
        await repo.expire_pending(db)
