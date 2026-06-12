from datetime import date
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserOut


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)
    name: str = Field(min_length=1, max_length=80)
    invite_code: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthOut(TokenPair):
    user: UserOut


class AccessTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PartnerOut(BaseModel):
    id: UUID
    name: str


class CoupleSummary(BaseModel):
    id: UUID
    budget: int
    wedding_date: date | None
    invite_code: str
    partner: PartnerOut | None


class MeOut(BaseModel):
    user: UserOut
    couple: CoupleSummary | None
