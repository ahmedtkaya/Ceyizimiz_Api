from datetime import date
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.auth import PartnerOut


class CoupleOut(BaseModel):
    id: UUID
    budget: int
    wedding_date: date | None
    invite_code: str
    users: list[PartnerOut]


class CoupleUpdate(BaseModel):
    budget: int | None = Field(default=None, gt=0)
    wedding_date: date | None = None


class InviteOut(BaseModel):
    invite_code: str
    invite_url: str


class JoinIn(BaseModel):
    invite_code: str = Field(min_length=1)
