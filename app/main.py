import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from uuid import uuid4

import httpx
import yaml
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from .calendar import Calendar
from .config import settings
from .database import engine
from .errors import DomainError
from .routers import auth, bookings, equipment, resources
from .services.bookings import expire_bookings

logger = logging.getLogger(__name__)


async def cancel_expired():
    while True:
        try:
            await expire_bookings()
        except SQLAlchemyError:
            logger.exception("Ошибка автоотмены броней")
        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    timeout = httpx.Timeout(2, connect=1)
    async with httpx.AsyncClient(
        base_url=settings.calendar_base_url, timeout=timeout
    ) as client:
        app.state.calendar = Calendar(client)
        task = asyncio.create_task(cancel_expired())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
            await engine.dispose()


app = FastAPI(title="Бронирование переговорных", lifespan=lifespan)
for module in (auth, resources, bookings, equipment):
    app.include_router(module.router, prefix="/api/v1")


@app.get("/api/v1/health")
async def health():
    return {"status": "ok"}


# Swagger UI показывает выданный контракт вместе с расширением.
contract = Path(__file__).resolve().parents[1] / "openapi.yaml"
schema = yaml.safe_load(contract.read_text(encoding="utf-8"))
app.openapi = lambda: schema

ERROR_STATUS = {
    "INVALID_REQUEST": 400,
    "UNAUTHORIZED": 401,
    "FORBIDDEN": 403,
    "NOT_FOUND": 404,
    "VALIDATION_ERROR": 422,
    "NON_WORKING_DAY": 422,
    "SLOT_TAKEN": 409,
    "RESOURCE_INACTIVE": 409,
    "BOOKING_LIMIT_REACHED": 409,
    "IDEMPOTENCY_MISMATCH": 409,
    "INVALID_STATE": 409,
    "EQUIPMENT_EXISTS": 409,
    "ALREADY_ATTACHED": 409,
}


def error_response(status: int, code: str, message: str, details=None):
    error = {
        "code": code,
        "message": message,
        "details": details or [],
        "request_id": str(uuid4()),
    }
    return JSONResponse({"error": error}, status_code=status)


@app.exception_handler(DomainError)
async def domain_error(request: Request, exc: DomainError):
    return error_response(ERROR_STATUS[exc.code], exc.code, str(exc), exc.details)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": ".".join(map(str, err["loc"][1:])),
            "issue": err["type"],
            "message": err["msg"],
        }
        for err in exc.errors()
    ]
    return error_response(
        422, "VALIDATION_ERROR", "Некорректные данные запроса", details
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    code = "NOT_FOUND" if exc.status_code == 404 else "INVALID_REQUEST"
    return error_response(exc.status_code, code, str(exc.detail))


@app.exception_handler(Exception)
async def internal_error(request: Request, exc: Exception):
    return error_response(500, "INTERNAL_ERROR", "Внутренняя ошибка сервиса")
