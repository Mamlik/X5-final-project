from datetime import UTC, datetime
from datetime import date as Date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

BookingStatus = Literal["pending", "confirmed", "cancelled"]


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class ResourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(ge=1, le=500)
    is_active: bool = True


class ResourceOut(ResourceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class BookingCreate(BaseModel):
    resource_id: int = Field(ge=1, le=2**63 - 1)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    comment: str | None = Field(default=None, max_length=500)

    @field_validator("starts_at", "ends_at")
    @classmethod
    def as_utc(cls, value: datetime) -> datetime:
        return value.astimezone(UTC)


class BookingOut(BookingCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    status: BookingStatus
    created_at: datetime
    calendar_data_stale: bool


class Slot(BaseModel):
    starts_at: datetime
    ends_at: datetime


class Availability(BaseModel):
    resource_id: int
    date: Date
    slots: list[Slot]


class EquipmentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)


class EquipmentOut(EquipmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class EquipmentLink(BaseModel):
    equipment_id: int = Field(ge=1, le=2**63 - 1)


class Pagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool


class Page[T](BaseModel):
    data: list[T]
    pagination: Pagination
