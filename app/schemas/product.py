from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.category import CategoryEnum


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: CategoryEnum
    price: int = Field(ge=0, default=0)
    store: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=500)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: CategoryEnum | None = None
    price: int | None = Field(default=None, ge=0)
    store: str | None = Field(default=None, max_length=80)
    note: str | None = Field(default=None, max_length=500)
    is_favorite: bool | None = None
    is_done: bool | None = None


class ProductOut(BaseModel):
    id: UUID
    name: str
    category: str
    price: int
    store: str | None
    note: str | None
    is_favorite: bool
    is_done: bool
    added_by: UUID
    added_by_name: str
    created_at: datetime
